"""Turn pasted job-post text into structured fields.

Plain text rules only: no network calls, no links opened, nothing saved.
A field that isn't clearly in the text stays empty instead of being guessed.
"""

import re
import sys
from datetime import datetime

from pydantic import BaseModel, Field

MAX_CHARS = 50_000


class JobPost(BaseModel):
    """The job post schema."""

    role: str | None = Field(None, description="Job title")
    company: str | None = Field(None, description="Hiring company")
    pay: str | None = Field(None, description="Pay, as written in the post")
    key_skills: list[str] = Field(default_factory=list, description="Skills the post asks for")
    deadline: str | None = Field(
        None, description="YYYY-MM-DD when the date is clear, otherwise as written"
    )
    source_link: str | None = Field(None, description="Link found in the text. Never opened.")


# "Label: value" names, lower case, for each field.
LABELS = {
    "role": ["role", "job title", "position", "title", "job"],
    "company": ["company", "company name", "employer", "organization", "organisation"],
    "pay": ["pay", "pay range", "salary", "salary range", "compensation", "rate", "hourly rate"],
    "key_skills": [
        "key skills", "skills", "required skills", "requirements", "qualifications",
        "tech stack", "must have", "must haves", "what you'll need", "what you will need",
    ],
    "deadline": [
        "deadline", "application deadline", "apply by", "closing date", "applications close",
    ],
    "source_link": [
        "source link", "source", "link", "job link", "url", "apply", "apply here", "apply at",
    ],
}
FIELD_BY_LABEL = {label: field for field, labels in LABELS.items() for label in labels}

# Used to pick skills out of full sentences. Extend this list as needed.
KNOWN_SKILLS = [
    "Python", "JavaScript", "TypeScript", "Node.js", "SQL", "Git", "GitHub", "Docker",
    "Kubernetes", "AWS", "Azure", "GCP", "MCP", "LangChain", "LangGraph", "RAG", "LLMs",
    "LLM", "Claude", "OpenAI", "Prompt engineering", "Evals", "Observability", "CI/CD",
    "n8n", "Zapier", "Power Automate", "Excel", "REST", "APIs", "React", "FastAPI", "Pandas",
]
CASE_SENSITIVE_SKILLS = {"Excel", "REST"}  # "excel at" and "the rest" are ordinary words

TITLE_WORD = re.compile(
    r"\b(?:engineer|developer|analyst|specialist|manager|architect|consultant|designer"
    r"|assistant|coordinator|administrator|scientist|lead|associate|technician)\b",
    re.I,
)
BULLET = re.compile(r"^\s*(?:[-*•·‣▪]|\d{1,2}[.)])\s+")
LABEL_LINE = re.compile(r"^([A-Za-z][A-Za-z' ]{1,30}):\s*(.*)$")
URL = re.compile(r"https?://[^\s<>()\[\]\"']+", re.I)

_CURRENCY = r"(?:US\$|A\$|C\$|[$£€₱]|\b(?:USD|EUR|GBP|PHP|AUD|CAD|SGD)\s?[$£€₱]?)\s?"
_AMOUNT = r"\d[\d,]*+(?:\.\d++)?+\s?+(?:k\b)?+(?!\s?(?:[mb]n?\b|million|billion))"
_PERIOD = r"\s?(?:/|per|an?)?\s?(?:hour|hr|day|week|month|mo|year|yr|annum|annually)\b"
PAY = re.compile(
    rf"{_CURRENCY}{_AMOUNT}"
    rf"(?:\s?(?:-|–|—|to)\s?(?:{_CURRENCY})?{_AMOUNT}(?:\s?(?:USD|EUR|GBP|PHP|AUD|CAD|SGD)\b)?"
    rf"(?:{_PERIOD})?|{_PERIOD})",
    re.I,
)
NOT_PAY = re.compile(r"\b(?:stipend|bonus|budget|raised|funding|revenue|allowance)\b", re.I)

_MONTH = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?"
    r"|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
)
_DATE = (
    rf"(?:\d{{4}}-\d{{2}}-\d{{2}}"
    rf"|{_MONTH}\.?\s\d{{1,2}}(?:st|nd|rd|th)?\b(?:,?\s\d{{4}}\b)?"
    rf"|\d{{1,2}}(?:st|nd|rd|th)?\s{_MONTH}\b\.?(?:,?\s\d{{4}}\b)?"
    r"|\d{1,2}/\d{1,2}/\d{2,4})"
)
DATE = re.compile(rf"\b{_DATE}", re.I)
DEADLINE_PHRASE = re.compile(
    r"\b(?:apply by|submit by|deadline(?: is)?|applications? closes?(?: on)?|closing date(?: is)?"
    rf"|closes on)\s(?:[a-z]{{3,9}}day,?\s)?({_DATE})",
    re.I,
)


def parse_job_post(text: str) -> JobPost:
    """Extract the job post fields from pasted text."""
    if not text.strip():
        raise ValueError("The job post text is empty.")
    if len(text) > MAX_CHARS:
        raise ValueError(f"The job post text is over {MAX_CHARS:,} characters.")

    lines = [_clean(line) for line in text.splitlines()]
    labelled = _labelled_values(lines)
    role, company = _role_and_company(lines, labelled)
    return JobPost(
        role=role,
        company=company,
        pay=labelled.get("pay") or _find_pay(lines),
        key_skills=_find_skills(lines),
        deadline=_find_deadline(lines, labelled),
        source_link=_find_link(lines, labelled),
    )


def _clean(line: str) -> str:
    """Drop Markdown bold and headings, and tidy spaces and apostrophes."""
    line = line.replace("**", "").replace("__", "").replace("’", "'")
    return re.sub(r"^#+\s*", "", re.sub(r"\s+", " ", line).strip())


def _label(line: str) -> tuple[str | None, str] | None:
    """Return (field, value) for a "Label: value" line. Field is None if unknown."""
    match = LABEL_LINE.match(BULLET.sub("", line))
    if not match:
        return None
    return FIELD_BY_LABEL.get(match[1].strip().lower()), match[2].strip()


def _labelled_values(lines: list[str]) -> dict[str, str]:
    """Collect the first value for each labelled field, except skills."""
    values: dict[str, str] = {}
    for i, line in enumerate(lines):
        found = _label(line)
        if not found or found[0] in (None, "key_skills") or found[0] in values:
            continue
        field, value = found
        if not value and i + 1 < len(lines) and not _label(lines[i + 1]):
            value = lines[i + 1]
        if value and len(value) <= 200:
            values[field] = value
    return values


def _role_and_company(
    lines: list[str], labelled: dict[str, str]
) -> tuple[str | None, str | None]:
    role, company = labelled.get("role"), labelled.get("company")

    if not role or not company:
        for line in lines:
            match = re.match(
                r"(.{1,60}?)(?: is|'re| are) (?:now )?(?:hiring|looking for|seeking)"
                r"(?: an?)? ([^.!,]{3,80})",
                line,
            )
            if not match:
                continue
            title = re.split(r" (?:to|who|with|for|in|that) ", match[2])[0].strip()
            if not TITLE_WORD.search(title):
                continue
            role = role or title
            who = match[1].strip()
            if not re.match(r"(?:we|our|my|the)\b", who, re.I):
                company = company or who
            break

    if not role:
        first = next((line for line in lines if line), "")
        if len(first) <= 100 and TITLE_WORD.search(first) and not first.endswith("."):
            role = first

    if role and not company and " at " in role:
        role, company = (part.strip() for part in role.split(" at ", 1))
    return role, company


def _find_pay(lines: list[str]) -> str | None:
    for line in lines:
        if NOT_PAY.search(line):
            continue
        for match in PAY.finditer(line):
            pay = match[0].strip()
            # "PHP 8.1 to 8.3" is the programming language, not pesos.
            if pay.upper().startswith("PHP") and not re.search(r"\d{3}|\d\s?k", pay, re.I):
                continue
            return pay
    return None


def _find_skills(lines: list[str]) -> list[str]:
    items: list[str] = []
    for i, line in enumerate(lines):
        found = _label(line)
        if found and found[0] == "key_skills":
            value = found[1]
        elif FIELD_BY_LABEL.get(line.lower()) == "key_skills":
            value = ""
        else:
            continue
        items += [value] if value else _list_after(lines[i + 1 :])

    skills: list[str] = []
    for item in items:
        for part in _split_list(item):
            # Short entries are skills already. Longer ones are sentences.
            skills += [part] if len(part.split()) <= 4 else _known_skills(part)
    if not skills:
        skills = _known_skills("\n".join(lines))
    return list({skill.lower(): skill for skill in reversed(skills)}.values())[::-1]


def _list_after(lines: list[str]) -> list[str]:
    """Return the bullets, or the plain lines, directly under a heading."""
    items: list[str] = []
    bullets = False
    for line in lines:
        if not line:
            if items and not bullets:
                break
            continue
        is_bullet = bool(BULLET.match(line))
        if items and is_bullet != bullets:
            break
        if not is_bullet and _label(line):
            break
        bullets = is_bullet
        items.append(BULLET.sub("", line))
    return items


def _split_list(text: str) -> list[str]:
    """Split on commas and similar, but not inside brackets."""
    parts, current, depth = [], "", 0
    for char in text:
        if char in ",;|•·" and depth == 0:
            parts.append(current)
            current = ""
            continue
        depth = max(0, depth + (char == "(") - (char == ")"))
        current += char
    parts.append(current)
    cleaned = (re.sub(r"^and ", "", part.strip()).rstrip(".").strip() for part in parts)
    return [part for part in cleaned if part]


def _known_skills(text: str) -> list[str]:
    found = []
    for skill in KNOWN_SKILLS:
        flags = 0 if skill in CASE_SENSITIVE_SKILLS else re.I
        match = re.search(rf"(?<!\w){re.escape(skill)}(?!\w)", text, flags)
        if match:
            found.append((match.start(), skill))
    return [skill for _, skill in sorted(found)]


def _find_deadline(lines: list[str], labelled: dict[str, str]) -> str | None:
    value = labelled.get("deadline")
    if value:
        match = DATE.search(value)
        return (_iso_date(match[0]) if match else None) or value
    for line in lines:
        if match := DEADLINE_PHRASE.search(line):
            return _iso_date(match[1]) or match[1]
    return None


def _iso_date(text: str) -> str | None:
    """Return YYYY-MM-DD, or None if the year is missing or the date is ambiguous."""
    text = re.sub(r"(?<=\d)(?:st|nd|rd|th)\b", "", text, flags=re.I)
    text = re.sub(r"\bsept\b", "Sep", text.replace(",", "").replace(".", ""), flags=re.I)
    for pattern in ("%Y-%m-%d", "%B %d %Y", "%b %d %Y", "%d %B %Y", "%d %b %Y"):
        try:
            return datetime.strptime(text, pattern).date().isoformat()
        except ValueError:
            continue
    return None


def _find_link(lines: list[str], labelled: dict[str, str]) -> str | None:
    """Prefer a labelled link, then one on an "apply" line, then the only link."""
    if urls := _urls(labelled.get("source_link", "")):
        return urls[0]
    for line in lines:
        if re.search(r"\bapply\b", line, re.I) and (urls := _urls(line)):
            return urls[0]
    urls = list(dict.fromkeys(_urls("\n".join(lines))))
    return urls[0] if len(urls) == 1 else None


def _urls(text: str) -> list[str]:
    return [url.rstrip(".,;:!?*") for url in URL.findall(text)]


if __name__ == "__main__":
    # Try it without an MCP client: run, paste a post, press Ctrl+Z then Enter.
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        print(parse_job_post(sys.stdin.read()).model_dump_json(indent=2))
    except ValueError as error:
        sys.exit(str(error))
