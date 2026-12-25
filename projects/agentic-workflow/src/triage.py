"""Triage a batch of job posts into shortlist, review and reject.

Each post goes through extract, recover (only if details are missing), score and
decide. Unclear posts go to a person. The steps are fixed rules: no AI model is
called, no links are opened, and text inside a post is never followed as an
instruction.

    uv run python src/triage.py data/eval_posts.jsonl --today 2027-01-04
"""

import argparse
import json
import re
import sys
import tomllib
from datetime import date
from pathlib import Path

from pydantic import BaseModel

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT.parent / "mcp-server" / "src"))
from job_post import JobPost, parse_job_post  # noqa: E402  (Project 1's extractor)

CRITERIA = tomllib.loads((PROJECT / "criteria.toml").read_text(encoding="utf-8"))
ORDER = {"shortlist": 0, "review": 1, "reject": 2}


class Triage(BaseModel):
    id: str
    decision: str
    score: int
    reasons: list[str]
    steps: list[str]
    post: JobPost


# Steps 1 and 2: extract, then try to recover if key details are missing.

TABLE_ROW = re.compile(r"^\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*$", re.M)
_MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"


def extract(text: str) -> tuple[JobPost, list[str]]:
    steps = ["extract"]
    if TABLE_ROW.search(text):
        text = _table_to_labels(text)
        steps.insert(0, "convert table")
    post = parse_job_post(text)
    if None in (post.role, post.company, post.deadline):
        again = parse_job_post(_chatty_to_labels(text))
        found = {f: getattr(again, f) for f in JobPost.model_fields
                 if getattr(post, f) in (None, []) and getattr(again, f)}
        if found:
            post = post.model_copy(update=found)
            steps.append(f"recover: {', '.join(found)}")
    return post, steps


def _table_to_labels(text: str) -> str:
    return TABLE_ROW.sub(r"\1: \2", text)


def _chatty_to_labels(text: str) -> str:
    """Add labelled lines for phrases such as "The job: ..." and "My team at ..."."""
    patterns = {
        "Role": r"\bthe (?:job|role|position)(?: is|:)\s(?:an? )?([^.,\n]{3,80})",
        "Company": r"\b(?:team|here|work) at ((?:[A-Z][\w&'-]*\s?){1,5})",
        "Deadline": rf"\bbefore ({_MONTH} \d{{1,2}},? \d{{4}}|\d{{1,2}} {_MONTH} \d{{4}})",
    }
    extra = []
    for label, pattern in patterns.items():
        flags = 0 if label == "Company" else re.I
        if match := re.search(pattern, text, flags):
            extra.append(f"{label}: {match[1].strip()}")
    return "\n".join([text, *extra])


# Step 3: check the facts the extractor doesn't cover.

NOT_REMOTE = re.compile(
    r"\bon-?site\b|\bin-office\b|\bhybrid\b|\bin our office\b|\bnot (?:a )?(?:fully )?remote\b"
    r"|\bno remote\b", re.I)
REMOTE = re.compile(
    r"\b(?:fully|100%) remote\b|\bremote[- ](?:role|position|job|team|company|first|work)\b"
    r"|\bwork from (?:anywhere|home|any country)\b", re.I)
LOCATION = re.compile(r"^\W*location\W+(.+)$", re.I | re.M)
LIMITED = re.compile(
    r"\b(?:residents|citizens) only\b|\bauthori[sz]ed to work in\b"
    r"|\bmust (?:live|reside|be based|be located) in\b|\b(?:US|USA|UK|EU|Canada)[- ]only\b", re.I)
YEARS = re.compile(r"\b(\d{1,2})\s?(?:\+|(?:-|–|to)\s?\d{1,2})?\s?(?:years|yrs)\b", re.I)


def remote_status(text: str) -> str:
    """Return "yes", "no", "limited" or "unclear"."""
    location = LOCATION.search(text)
    if NOT_REMOTE.search(text) or (location and "remote" not in location[1].lower()):
        return "no"
    if not location and not REMOTE.search(text):
        return "unclear"
    return "limited" if LIMITED.search(text) else "yes"


def has_term(term: str, text: str) -> bool:
    return bool(re.search(rf"(?<!\w){re.escape(term)}(?!\w)", text, re.I))


# Step 4: score against criteria.toml and decide.

def triage(job_id: str, text: str, today: date) -> Triage:
    post, steps = extract(text)
    points, limits = CRITERIA["points"], CRITERIA["limits"]
    score, reasons, stops, checks = 0, [], [], []

    remote = remote_status(text)
    if remote == "yes":
        score += points["remote"]
        reasons.append("Fully remote")
    elif remote == "limited":
        score += points["remote"]
        checks.append("Remote, but only for people in certain places")
    elif remote == "no":
        stops.append("Not fully remote")
    else:
        checks.append("The post doesn't clearly say whether it is remote")

    role = post.role or ""
    subject = any(has_term(t, role) for t in CRITERIA["role"]["subjects"])
    builder = any(has_term(t, role) for t in CRITERIA["role"]["builders"])
    if not role:
        checks.append("Couldn't find the job title")
    elif subject and builder:
        score += points["role"]
        reasons.append("The title matches the target roles")
    elif subject:
        score += points["role"] // 2
        reasons.append("The title is related, but may not be a building role")
    else:
        reasons.append("The title doesn't match the target roles")

    # Only extracted skills count, so repeating keywords elsewhere adds nothing.
    skills = " | ".join(post.key_skills)
    groups = [g for g, terms in CRITERIA["skills"].items() if any(has_term(t, skills) for t in terms)]
    score += min(points["skill"] * len(groups), points["max_skills"])
    reasons.append(f"Matching skills: {', '.join(groups)}" if groups else "No matching skills")

    years = max((int(y) for y in YEARS.findall(text)), default=0)
    if years > limits["max_years_experience"]:
        checks.append(f"Asks for {years} or more years of experience")

    try:
        if post.deadline and date.fromisoformat(post.deadline) < today:
            stops.append(f"Closed on {post.deadline}")
    except ValueError:
        reasons.append(f"Check the deadline, which is written as {post.deadline}")

    if stops or score < CRITERIA["thresholds"]["review"]:
        decision = "reject"
    elif checks or score < CRITERIA["thresholds"]["shortlist"]:
        decision = "review"
    else:
        decision = "shortlist"
    return Triage(id=job_id, decision=decision, score=score, reasons=stops + checks + reasons,
                  steps=[*steps, "score", f"decide: {decision}"], post=post)


def triage_batch(posts: list[dict], today: date) -> list[Triage]:
    """Triage every post and rank the results. A post that can't be read goes to a person."""
    results = []
    for item in posts:
        try:
            results.append(triage(item["id"], item["input"], today))
        except ValueError as error:
            results.append(Triage(id=item["id"], decision="review", score=0, post=JobPost(),
                                  reasons=[f"Couldn't read the post: {error}"], steps=["failed"]))
    return sorted(results, key=lambda r: (ORDER[r.decision], -r.score, r.id))


def load_posts(path: Path) -> list[dict]:
    """Read id and input only, so labels in the file can't affect a decision."""
    rows = (json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line)
    return [{"id": row["id"], "input": row["input"]} for row in rows]


def to_markdown(results: list[Triage], today: date) -> str:
    out = ["# Job shortlist", "", f"{len(results)} posts, triaged as of {today}."]
    titles = {"shortlist": "Shortlist", "review": "Needs your decision", "reject": "Rejected"}
    for decision, title in titles.items():
        group = [r for r in results if r.decision == decision]
        out += ["", f"## {title} ({len(group)})", ""]
        for rank, r in enumerate(group, 1):
            out.append(f"{rank}. **{r.post.role or 'Title not found'}**, "
                       f"{r.post.company or 'company not found'} (`{r.id}`), score {r.score}")
            out.append(f"   - Why: {'. '.join(r.reasons)}.")
            if decision != "reject":
                out.append(f"   - Pay: {r.post.pay or 'not found'}. "
                           f"Deadline: {r.post.deadline or 'not found'}. "
                           f"Link: {r.post.source_link or 'not found'}")
    return "\n".join(out) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Rank job posts against criteria.toml.")
    parser.add_argument("posts", type=Path, help="JSON Lines file with id and input")
    parser.add_argument("--today", type=date.fromisoformat, default=date.today())
    parser.add_argument("--out", type=Path, help="save the shortlist here instead of printing it")
    args = parser.parse_args()
    text = to_markdown(triage_batch(load_posts(args.posts), args.today), args.today)
    if args.out:
        args.out.write_text(text, encoding="utf-8", newline="\n")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(text)


if __name__ == "__main__":
    main()
