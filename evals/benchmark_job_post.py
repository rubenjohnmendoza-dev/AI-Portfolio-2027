"""Benchmark the extract_job_post MCP tool on 20 invented job posts.

Run from the repository root:
    uv run --frozen --directory projects/mcp-server python ../../evals/benchmark_job_post.py

Latency and accuracy are measured. The manual baseline is a model based on text
length. No human was timed. Results go to evals/benchmark-results.md.
"""

import asyncio
import json
import platform
import re
import statistics
import sys
import time
from datetime import date
from pathlib import Path

from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

EVALS = Path(__file__).resolve().parent
SERVER = EVALS.parent / "projects" / "mcp-server" / "src" / "server.py"
POSTS_FILE = EVALS / "job-post-timing-set.md"
RESULTS_FILE = EVALS / "benchmark-results.md"

FIELDS = ["role", "company", "pay", "key_skills", "deadline", "source_link"]
RUNS_PER_POST = 20
READING_WPM = 238  # Average silent reading speed for English non-fiction (Brysbaert, 2019).
READING_CHARS_PER_WORD = 6  # Five letters plus a space.
TYPING_WPM = 40
TYPING_CHARS_PER_WORD = 5  # The usual definition of a "word" in typing speed.
PROJECT_2 = "## Project 2: job triage workflow"
BASELINE_LABEL = (
    "Estimated manual baseline (modeled from text length; not a human stopwatch measurement)"
)


def truth(role, company, pay, skills, deadline, link):
    return dict(zip(FIELDS, (role, company, pay, skills, deadline, link), strict=True))


# Correct answers, written by reading the posts and not by running the tool.
# "Nice to have" skills don't count. Dates without a clear year, month and day stay as written.
SAVED_TRUTH = [
    truth("Customer Support Automation Specialist", "Example Lantern Goods",
          "USD 18 - 24 per hour", ["Zapier", "Python", "Excel", "REST APIs"],
          "2027-02-05", "https://example.com/jobs/lantern-101"),
    truth("AI Operations Analyst", "Example Cedar Freight", "$3,200 to $4,100 per month",
          ["SQL", "Python", "Claude", "evals"],
          "2027-02-12", "https://example.com/careers/cedar-ai-ops"),
    truth("MCP Developer", "Example Bluebird Clinics", "€52,000 - €61,000 per year",
          ["TypeScript", "Node.js", "MCP servers", "Docker", "Git"],
          "2027-02-19", "https://example.com/openings/bluebird-mcp"),
    truth("Workflow Automation Engineer", "Example Saltwater Books", "₱95,000 per month",
          ["n8n", "JavaScript", "PostgreSQL", "webhooks"],
          "2027-03-01", "https://example.com/work/saltwater-automation"),
    truth("Forward-Deployed AI Engineer", "Example Quarry Analytics", "$45 to $60 per hour",
          ["Python", "FastAPI", "RAG", "Clear written English", "Observability basics"],
          "2027-03-10", "https://example.com/join/quarry-fde"),
]


# Each layout turns one invented record into a post. "due" is the date as written.
def markdown(r):
    skills = "\n".join(f"* {s}" for s in r["key_skills"])
    return (f"# {r['role']}\n\n**Company:** {r['company']}\n**Salary:** {r['pay']}\n\n"
            f"## Requirements\n\n{skills}\n\n## Nice to have\n\n* Rust\n\n"
            f"**Application deadline:** {r['due']}\n**Apply here:** {r['source_link']}")


def prose(r):
    *first, last = r["key_skills"]
    return (f"{r['company']} is looking for a {r['role']} to join a friendly remote team.\n\n"
            f"Most days you will work with {', '.join(first)} and {last}, and share short "
            f"written updates.\n\nWe pay {r['pay']}. Apply by {r['due']} at {r['source_link']}.")


def value_on_next_line(r):
    skills = "\n".join(f"• {s}" for s in r["key_skills"])
    return (f"Position:\n{r['role']}\n\nEmployer:\n{r['company']}\n\nCompensation:\n{r['pay']}"
            f"\n\nSkills:\n{skills}\n\nClosing date:\n{r['due']}\n\nLink:\n{r['source_link']}")


def table(r):
    return (f"| Detail | Information |\n|---|---|\n| Role | {r['role']} |\n"
            f"| Company | {r['company']} |\n| Pay | {r['pay']} |\n"
            f"| Skills | {', '.join(r['key_skills'])} |\n| Deadline | {r['due']} |\n"
            f"| Apply | {r['source_link']} |")


def chatty(r):
    skills = ", ".join(r["key_skills"])
    return (f"Hi everyone! My team at {r['company']} has an opening.\n\n"
            f"The job: {r['role']}, fully remote. Budget for the role is {r['pay']}.\n"
            f"You should be comfortable with {skills}.\n\n"
            f"Company site: https://example.com/about-us\n"
            f"Send your application before {r['due']} using {r['source_link']}. Thank you!")


def compact(r):
    return (f"{r['role']} at {r['company']}\nRemote | Full time\nPay range: {r['pay']}\n"
            f"Tech stack: {'; '.join(r['key_skills'])}\nApply by: {r['due']}\n"
            f"URL: {r['source_link']}")


def partial(r):
    """Leaves out pay and deadline. The right answer for both is empty."""
    skills = "\n".join(f"{i}. {s}" for i, s in enumerate(r["key_skills"], 1))
    return (f"Job title: {r['role']}\nOrganization: {r['company']}\n\nMust have:\n{skills}\n\n"
            f"Pay is discussed at the first interview. Applications are reviewed as they arrive."
            f"\n\nJob link: {r['source_link']}")


LAYOUTS = [markdown, prose, value_on_next_line, table, chatty, compact, partial]

# role, company, pay, skills, date as written, correct date, link name
RECORDS = [
    ("AI Workflow Engineer", "Example Pebble Travel", "$70,000 - $85,000 per year",
     ["Python", "LangGraph", "PostgreSQL"], "April 2, 2027", "2027-04-02", "pebble-1"),
    ("Automation Specialist", "Example Willow Foods", "$28 to $34 per hour",
     ["Zapier", "Airtable", "SQL"], "9 April 2027", "2027-04-09", "willow-2"),
    ("MCP Engineer", "Example Copper Learning", "£48,000 - £56,000 per year",
     ["MCP", "TypeScript", "OAuth"], "2027-04-16", "2027-04-16", "copper-3"),
    ("Support Operations Analyst", "Example Meadow Telecom", "USD 2,400 - 2,900 per month",
     ["Excel", "Power BI", "Zendesk"], "April 23, 2027", "2027-04-23", "meadow-4"),
    ("Agentic Workflow Engineer", "Example Tidal Energy", "€60 to €72 per hour",
     ["Claude", "Evals", "Docker"], "30 April 2027", "2027-04-30", "tidal-5"),
    ("Integration Developer", "Example Birch Insurance", "$5,100 - $6,000 per month",
     ["Node.js", "REST APIs", "Redis"], "05/06/2027", "05/06/2027", "birch-6"),
    ("Prompt Engineer", "Example Coral Media", None,
     ["Prompt engineering", "Python", "Git"], None, None, "coral-7"),
    ("Data Automation Engineer", "Example Summit Outdoors", "₱110,000 per month",
     ["Python", "Airflow", "AWS"], "14th May 2027", "2027-05-14", "summit-8"),
    ("AI Solutions Consultant", "Example Harvest Bank", "$95k - $115k per year",
     ["RAG", "Azure", "Terraform"], "May 21, 2027", "2027-05-21", "harvest-9"),
    ("Process Automation Lead", "Example Violet Pharmacy", "A$55 to A$65 per hour",
     ["Power Automate", "SharePoint", "SQL"], "28 May 2027", "2027-05-28", "violet-10"),
    ("Technical Support Engineer", "Example Granite Hosting", "$3,000 to $3,700 per month",
     ["Linux", "Bash", "Observability"], "June 4", "June 4", "granite-11"),
    ("Chatbot Developer", "Example Orchard Hotels", "€38,000 - €46,000 per year",
     ["JavaScript", "Dialogflow", "APIs"], "June 11, 2027", "2027-06-11", "orchard-12"),
    ("AI Quality Analyst", "Example Falcon Games", "USD 22 - 27 per hour",
     ["Evals", "Python", "Technical writing"], "18 June 2027", "2027-06-18", "falcon-13"),
    ("Platform Engineer", "Example Juniper Robotics", None,
     ["Kubernetes", "Docker", "CI/CD"], None, None, "juniper-14"),
    ("Automation Engineer", "Example Marble Museum", "C$75,000 to C$88,000 per year",
     ["n8n", "Python", "Google Sheets"], "June 25, 2027", "2027-06-25", "marble-15"),
]


def load_posts():
    """Return (name, layout, text, truth) for all 20 posts."""
    saved = re.findall(
        r"^## Post \d+\s+```text\n(.*?)\n```", POSTS_FILE.read_text(encoding="utf-8"), re.M | re.S
    )
    posts = [
        (f"Saved {i}", "saved", text, answer)
        for i, (text, answer) in enumerate(zip(saved, SAVED_TRUTH, strict=True), 1)
    ]
    for i, (role, company, pay, skills, due, deadline, slug) in enumerate(RECORDS):
        answer = truth(role, company, pay, skills, deadline, f"https://example.com/jobs/{slug}")
        layout = LAYOUTS[i % len(LAYOUTS)]
        text = layout({**answer, "due": due})
        posts.append((f"Synthetic {i + 1}", layout.__name__, text, answer))

    for name, _, text, answer in posts:  # Catch mistakes in the answers themselves.
        for field in ("role", "company", "pay", "source_link"):
            assert answer[field] is None or answer[field] in text, (name, field)
        assert all(skill in text for skill in answer["key_skills"]), name
    assert len(posts) == 20
    return posts


def normal(value):
    return re.sub(r"\s+", " ", value).strip().lower() if value else None


def skill_set(skills):
    """Ignore order and case, and treat "Python and SQL" as two skills."""
    return {part.strip().lower() for skill in skills for part in skill.split(" and ")}


def is_correct(field, got, expected):
    if field == "key_skills":
        return skill_set(got) == skill_set(expected)
    return normal(got) == normal(expected)


def reading_seconds(chars):
    return chars / READING_CHARS_PER_WORD / READING_WPM * 60


def typing_seconds(chars):
    return chars / TYPING_CHARS_PER_WORD / TYPING_WPM * 60


def as_row(fields):
    values = (", ".join(v) if isinstance(v, list) else v for v in fields.values())
    return " ".join(v for v in values if v)


async def run(posts):
    params = StdioServerParameters(command=sys.executable, args=[str(SERVER)])
    results = []
    async with Client(stdio_client(params)) as client:
        await client.call_tool("extract_job_post", {"text": "Role: Warm-up"})  # Not counted.
        for name, layout, text, answer in posts:
            timings = []
            for _ in range(RUNS_PER_POST):
                start = time.perf_counter()
                response = await client.call_tool("extract_job_post", {"text": text})
                timings.append((time.perf_counter() - start) * 1000)
            if response.is_error or not response.structured_content:
                raise RuntimeError(f"Tool failed on {name}: {response.content}")
            got = response.structured_content
            correct = {f: is_correct(f, got[f], answer[f]) for f in FIELDS}
            fixes = as_row({f: answer[f] for f in FIELDS if not correct[f]})
            results.append({
                "name": name, "layout": layout, "got": got, "answer": answer,
                "ms": statistics.median(timings),
                "correct": correct,
                "manual_s": reading_seconds(len(text)) + typing_seconds(len(as_row(answer))),
                "check_s": reading_seconds(len(text) + len(as_row(got)))
                + typing_seconds(len(fixes)),
            })
    return results


def cell(value):
    if isinstance(value, list):
        value = ", ".join(value)
    return str(value or "(empty)").replace("|", "\\|")


def report(results):
    count = len(results)
    total_fields = count * len(FIELDS)
    right = sum(sum(r["correct"].values()) for r in results)
    perfect = sum(all(r["correct"].values()) for r in results)
    latency = statistics.mean(r["ms"] for r in results)
    manual = sum(r["manual_s"] for r in results)
    auto = sum(r["ms"] for r in results) / 1000
    checked = auto + sum(r["check_s"] for r in results)

    def saved(after):
        share = (manual - after) / manual
        percent = "over 99.9%" if share > 0.999 else f"{share:.1%}"
        return f"{(manual - after) / 60:.1f} min ({percent})"

    out = [
        "# Benchmark results: extract_job_post",
        "",
        f"Generated by `evals/benchmark_job_post.py` on {date.today()} "
        f"({platform.system()} {platform.release()}, Python {platform.python_version()}). "
        "Don't edit by hand, except the Project 2 section.",
        "",
        "**Accuracy and latency are measured. The manual baseline and time saved are "
        "estimates. No human was timed.**",
        "",
        "## Summary",
        "",
        "| Metric | Result | Type |",
        "|---|---|---|",
        f"| Invented job posts | {count} | |",
        f"| Average field accuracy | {right / total_fields:.1%} ({right} of {total_fields} "
        "fields) | Measured |",
        f"| Posts with all 6 fields correct | {perfect} of {count} | Measured |",
        f"| Average latency per post | {latency:.2f} ms | Measured |",
        f"| {BASELINE_LABEL}, total | {manual / 60:.1f} min | Estimated |",
        f"| Median per post, estimated manual / tool | "
        f"{statistics.median(r['manual_s'] for r in results):.1f} s / "
        f"{statistics.median(r['ms'] for r in results):.2f} ms | Estimated / measured |",
        f"| Total automated time, tool only | {auto:.3f} s | Measured |",
        f"| Estimated time saved, tool only | {saved(auto)} | Estimated |",
        f"| Total time with modeled human checking and fixing | {checked / 60:.1f} min | Estimated |",
        f"| Estimated time saved with modeled human checking and fixing | {saved(checked)} | Estimated |",
        "",
        "The tool-only saving is an upper limit. It leaves out pasting the post, Claude's own "
        "response time, checking the output and fixing errors. Modeled checking and fixing adds one "
        "read of the post and output, plus typing the correct value for every wrong field.",
        "",
        "## Accuracy by field",
        "",
        "| Field | Correct | Accuracy |",
        "|---|---|---|",
    ]
    for field in FIELDS:
        n = sum(r["correct"][field] for r in results)
        out.append(f"| `{field}` | {n} of {count} | {n / count:.0%} |")
    out += [
        "",
        "## Results by post",
        "",
        f"| Post | Layout | Correct fields | Latency (ms) | {BASELINE_LABEL} (s) |",
        "|---|---|---|---|---|",
    ]
    for r in results:
        out.append(f"| {r['name']} | {r['layout']} | {sum(r['correct'].values())} of "
                   f"{len(FIELDS)} | {r['ms']:.2f} | {r['manual_s']:.1f} |")
    out += ["", "## Every error", "", "| Post | Field | Expected | Tool returned |",
            "|---|---|---|---|"]
    out += [
        f"| {r['name']} | `{f}` | {cell(r['answer'][f])} | {cell(r['got'][f])} |"
        for r in results for f in FIELDS if not r["correct"][f]
    ] or ["| None | | | |"]
    out += [
        "",
        "## Method",
        "",
        f"- **Latency:** the median of {RUNS_PER_POST} calls per post through a real local MCP "
        "connection, after one warm-up call. Server start-up is not included.",
        "- **Accuracy:** a field is right only if it matches the known answer, ignoring case and "
        "extra spaces. `key_skills` must match the full set, in any order. One missing or extra "
        "skill makes the field wrong. Leaving a field empty is right when the post doesn't state "
        f"it, which applies to {sum(not v for r in results for v in r['answer'].values())} "
        "fields here.",
        f"- **Manual estimate:** read the whole post once at {READING_WPM} words per minute "
        f"({READING_CHARS_PER_WORD} characters per word), then type the six correct values at "
        f"{TYPING_WPM} words per minute ({TYPING_CHARS_PER_WORD} characters per word).",
        "- **Limits of the estimate:** someone who copies and pastes could be faster than the "
        "model. Someone who pauses, switches windows or fixes typos could be slower.",
        "- **Limits of the data:** the posts are invented, and the benchmark and tool were built "
        "in the same project. Accuracy on real job posts is unknown.",
        "",
        "## Extracted fields",
        "",
        "```json",
        *(json.dumps({"post": r["name"], **r["got"]}, ensure_ascii=False) for r in results),
        "```",
        "",
    ]
    return "\n".join(out)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    text = report(asyncio.run(run(load_posts())))
    if RESULTS_FILE.exists():  # Keep the hand-written Project 2 section.
        _, marker, project_2 = RESULTS_FILE.read_text(encoding="utf-8").partition(PROJECT_2)
        text += marker and f"\n{marker}{project_2}"
    RESULTS_FILE.write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
