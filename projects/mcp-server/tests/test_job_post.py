"""Tests for the job post tool. Every post here is invented."""

from pathlib import Path

import pytest
from mcp import Client

from job_post import MAX_CHARS, parse_job_post
from server import mcp

SAMPLE = (Path(__file__).parent / "samples" / "invented_job_post.txt").read_text(encoding="utf-8")
EXPECTED = {
    "role": "AI Automation Engineer",
    "company": "Example Harbor Labs (invented)",
    "pay": "USD 25 - 35 per hour",
    "key_skills": ["Python", "MCP servers", "Git and GitHub", "SQL", "Docker"],
    "deadline": "2027-01-31",
    "source_link": "https://example.com/jobs/ai-automation-engineer",
}


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_tool_returns_structured_json():
    async with Client(mcp, raise_exceptions=True) as client:
        result = await client.call_tool("extract_job_post", {"text": SAMPLE})
    assert result.structured_content == EXPECTED


def test_post_without_labels():
    post = parse_job_post(
        "Example Finch Studio is hiring an MCP Engineer to connect our tools.\n"
        "We raised $20M last year and offer a $500 per year learning stipend.\n"
        "You will use Python, TypeScript and Docker. You excel at teamwork.\n"
        "The range is $90k–$120k per year.\n"
        "Read about us at https://example.com/about.\n"
        "Apply by 5 March 2027 at https://example.com/jobs/42."
    )
    assert post.model_dump() == {
        "role": "MCP Engineer",
        "company": "Example Finch Studio",
        "pay": "$90k–$120k per year",
        "key_skills": ["MCP", "Python", "TypeScript", "Docker"],
        "deadline": "2027-03-05",
        "source_link": "https://example.com/jobs/42",
    }


def test_missing_fields_stay_empty():
    post = parse_job_post("We need some help with a few things. Message us.")
    assert post.model_dump() == {
        "role": None,
        "company": None,
        "pay": None,
        "key_skills": [],
        "deadline": None,
        "source_link": None,
    }


def test_markdown_and_role_at_company():
    post = parse_job_post(
        "## Workflow Engineer at Example Pine Co\n\n**Salary:** ₱80,000 per month\n\n"
        "### Requirements\n\n* n8n\n* Cloud (AWS, GCP)\n"
    )
    assert (post.role, post.company) == ("Workflow Engineer", "Example Pine Co")
    assert post.pay == "₱80,000 per month"
    assert post.key_skills == ["n8n", "Cloud (AWS, GCP)"]


@pytest.mark.parametrize(
    ("written", "expected"),
    [
        ("2027-02-10", "2027-02-10"),
        ("Friday, 5th Feb 2027, 11:59 PM", "2027-02-05"),
        ("03/04/2027", "03/04/2027"),  # March or April? Leave it as written.
        ("January 31", "January 31"),  # No year given.
        ("Rolling", "Rolling"),
    ],
)
def test_deadline(written, expected):
    assert parse_job_post(f"Deadline: {written}").deadline == expected


@pytest.mark.parametrize("line", ["We use PHP 8.1 to 8.3", "Revenue grew $5-10M", "A $20M company"])
def test_other_numbers_are_not_pay(line):
    assert parse_job_post(line).pay is None


def test_unclear_links_are_not_guessed():
    assert parse_job_post("https://example.com/a\nhttps://example.com/b").source_link is None


@pytest.mark.parametrize("text", ["", "  \n ", "x" * (MAX_CHARS + 1)])
def test_bad_input_is_rejected(text):
    with pytest.raises(ValueError):
        parse_job_post(text)


@pytest.mark.parametrize("chunk", ["$1", "1,", "a ", "(,", "$1 - ", "- a\n", "Skills:\n", "a is "])
def test_large_input_is_fast(chunk):
    """Awkward text at the size limit must not hang the server."""
    import time

    start = time.perf_counter()
    parse_job_post((chunk * MAX_CHARS)[:MAX_CHARS])
    assert time.perf_counter() - start < 5
