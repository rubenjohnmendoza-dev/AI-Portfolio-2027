"""Freeze a small benchmark of real, public remote job posts.

    python -X utf8 evals/build_public_dataset.py RAW_FOLDER

Downloads public job feeds into RAW_FOLDER (an empty folder outside the repository), picks
posts with a fixed rule, removes identifying details, and writes two files:

- posts.local.jsonl: the sanitized text. Git ignores it, because the text belongs to the employers.
- manifest.jsonl: source link, title, location and a SHA-256 of the text. This one is committed.

Labels are added to the manifest by hand afterwards. The script refuses to replace a frozen set.
Feeds change every hour, so a new run gives a different set. No LinkedIn data is used.
"""

import argparse
import hashlib
import html
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

OUT = Path(__file__).resolve().parent / "datasets" / "public-job-posts"
SEARCHES = ["ai automation engineer", "agentic", "mcp", "llm engineer", "ai engineer",
            "forward deployed", "n8n"]
FEEDS = {
    "remotive": "https://remotive.com/api/remote-jobs",
    "remoteok": "https://remoteok.com/api",
    "jobicy": "https://jobicy.com/api/v2/remote-jobs?count=100",
    **{f"arbeitnow-{n}": f"https://www.arbeitnow.com/api/job-board-api?page={n}" for n in (1, 2, 3)},
    **{f"himalayas-{q.replace(' ', '-')}-{w}":
       f"https://himalayas.app/jobs/api/search?q={q.replace(' ', '%20')}&worldwide={w}"
       for q in SEARCHES for w in ("true", "false")},
}
SUBJECT = re.compile(r"\b(?:ai|llm|agent(?:s|ic)?|automation|mcp|n8n|forward[- ]deployed)\b", re.I)
BUILDER = re.compile(r"\b(?:engineer|developer|builder|architect)\b", re.I)
# How many posts to take from each group. "General" posts are split evenly between four boards.
TARGET_WORLDWIDE, TARGET_LIMITED, GENERAL_PER_BOARD = 12, 8, 2


def download(raw: Path) -> None:
    def get(item: tuple[str, str]) -> None:
        path = raw / f"{item[0]}.json"
        if not path.exists():
            request = urllib.request.Request(item[1], headers={"User-Agent": "job-triage-eval/1.0"})
            with urllib.request.urlopen(request, timeout=60) as response:
                path.write_bytes(response.read())

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(get, FEEDS.items()))


def read_feeds(raw: Path) -> list[dict]:
    """Return every post in one shape: board, link, title, company, location, body."""
    def load(name: str):
        return json.loads((raw / f"{name}.json").read_text(encoding="utf-8"))

    posts = [("remotive", j["url"], j["title"], j["company_name"], j["candidate_required_location"],
              j["description"]) for j in load("remotive")["jobs"]]
    posts += [("remoteok", j["url"], j["position"], j["company"], j.get("location") or "",
               j["description"]) for j in load("remoteok") if "position" in j]
    posts += [("jobicy", j["url"], j["jobTitle"], j["companyName"], j["jobGeo"], j["jobDescription"])
              for j in load("jobicy")["jobs"]]
    for name in FEEDS:
        if name.startswith("arbeitnow"):
            posts += [("arbeitnow", j["url"], j["title"], j["company_name"], j["location"],
                       j["description"]) for j in load(name)["data"] if j["remote"]]
        elif name.startswith("himalayas"):
            for j in load(name)["jobs"]:
                places = j["locationRestrictions"] or ["Worldwide"]
                more = f" and {len(places) - 12} more countries" if len(places) > 12 else ""
                posts.append(("himalayas", j["guid"], j["title"], j["companyName"],
                              ", ".join(places[:12]) + more, j["description"]))
    keys = ("board", "link", "title", "company", "location", "body")
    return list({p[1]: dict(zip(keys, p, strict=True)) for p in posts}.values())


def plain(text: str) -> str:
    """Turn HTML into text with one line per block."""
    try:  # Remote OK sends UTF-8 that was decoded as Latin-1.
        text = text.encode("latin-1").decode("utf-8")
    except UnicodeError:
        pass
    text = html.unescape(text) if "&lt;" in text else text
    text = re.sub(r"<li[^>]*>", "\n- ", text)
    text = re.sub(r"<br\s*/?>|</(?:p|div|li|ul|ol|h\d|tr)>", "\n", text)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text)).replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\s*\n\s*", "\n", text).strip()


def sanitize(post: dict) -> str:
    text = plain(post["body"])
    # Remote OK adds a line with a code made from the reader's IP address. Drop it.
    text = re.sub(r"Please mention the word.*", "", text, flags=re.S)
    text = f"Role: {plain(post['title'])}\nLocation: Remote ({post['location'] or 'no limit listed'})\n\n{text}"
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "[email]", text)
    text = re.sub(r"(?:https?://|www\.)\S+", "[link]", text)
    text = re.sub(r"\+?\d[\d ().-]{8,}\d", "[phone]", text)
    company = re.sub(r",?\s*(?:inc|llc|ltd|gmbh|corp)\.?$", "", post["company"].strip(), flags=re.I)
    for name in {post["company"].strip(), company}:
        if len(name) > 2:
            text = re.sub(rf"(?<!\w){re.escape(name)}(?!\w)", "[company]", text, flags=re.I)
    return text.strip()


def choose(posts: list[dict]) -> list[dict]:
    """Pick posts in hash order, at most one per company, so nobody chooses by content."""
    def in_english(post: dict) -> bool:
        words = re.findall(r"[a-z]+", plain(post["body"]).lower())
        return len(words) > 60 and sum(w in ("the", "and", "you", "with") for w in words) / len(words) > 0.03

    ordered = sorted(posts, key=lambda p: hashlib.sha256(p["link"].encode()).hexdigest())
    chosen, companies = [], set()

    def take(group: str, count: int, wanted) -> None:
        for post in ordered:
            if count and post["company"] not in companies and wanted(post) and in_english(post):
                companies.add(post["company"])
                chosen.append({**post, "group": group})
                count -= 1

    def target(post: dict) -> bool:
        return bool(SUBJECT.search(post["title"]) and BUILDER.search(post["title"]))

    take("target-worldwide", TARGET_WORLDWIDE, lambda p: target(p) and p["location"] == "Worldwide")
    take("target-limited", TARGET_LIMITED, lambda p: target(p) and p["location"] != "Worldwide")
    for board in ("remotive", "remoteok", "jobicy", "arbeitnow"):
        take("general", GENERAL_PER_BOARD, lambda p, board=board: p["board"] == board and not target(p))
    return chosen


def main() -> None:
    parser = argparse.ArgumentParser(description="Freeze real public job posts for evals.")
    parser.add_argument("raw", type=Path, help="empty folder outside the repository for downloads")
    raw = parser.parse_args().raw
    if (OUT / "manifest.jsonl").exists():
        sys.exit("The dataset is already frozen. Nothing was changed.")
    raw.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    download(raw)
    posts = read_feeds(raw)
    manifest, texts = [], []
    for number, post in enumerate(choose(posts), 1):
        text = sanitize(post)
        texts.append({"id": f"p{number:02}", "input": text})
        manifest.append({
            "id": f"p{number:02}", "group": post["group"], "board": post["board"],
            "source": post["link"], "title": plain(post["title"]), "location": post["location"],
            "retrieved": datetime.now(UTC).date().isoformat(), "characters": len(text),
            "sha256": hashlib.sha256(text.encode()).hexdigest(), "expected": None, "why": None,
        })
    for name, rows in (("posts.local.jsonl", texts), ("manifest.jsonl", manifest)):
        (OUT / name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                encoding="utf-8", newline="\n")
    print(f"{len(posts)} unique posts found, {len(manifest)} frozen in {OUT.name}")


if __name__ == "__main__":
    main()
