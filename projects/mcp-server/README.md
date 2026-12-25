# Custom MCP Server: Job post tracker

## What it does

Paste the text of a job post and get the key details back as structured JSON. This first version extracts the details. It does not save or list posts yet.

| Tool | What it does |
|---|---|
| `extract_job_post` | Takes job-post text and returns the fields below |
| `hello` | Quick connection check |

### Job post schema

| Field | Type | Notes |
|---|---|---|
| `role` | text or null | Job title |
| `company` | text or null | Hiring company |
| `pay` | text or null | As written in the post, not converted |
| `key_skills` | list | Empty if none are found |
| `deadline` | text or null | `YYYY-MM-DD` when the date is clear, otherwise as written |
| `source_link` | text or null | Found in the text, never opened |

An empty field means the post didn't clearly state it. The tool doesn't guess.

## Stack

- Python 3.13 (this project only), managed with uv
- Official MCP Python SDK (`mcp`) v2
- pytest

## Demo

- [CLI demo with real output](../../demos/cli-demo-output.md#project-1-job-post-tracker)
- Loom video: optional, may be added later

### 60-second demo plan

- 0–10s: the problem: copying details from job posts into a tracker by hand
- 10–45s: paste the invented sample post into Claude, which calls `extract_job_post` and returns the fields
- 45–60s: the benchmark result: 80.8% field accuracy, and time saved shown as an estimate

## Problem it solves

Job posts all use different layouts, so comparing them means finding and retyping the same six details each time. How often this happens has not been measured.

## Business impact

**The manual baseline is estimated from text length, not measured with a stopwatch.** Accuracy and latency are measured on 20 invented job posts.

| Metric | Result | Type |
|---|---|---|
| Field accuracy | 80.8% (97 of 120 fields) | Measured |
| Posts with all 6 fields correct | 13 of 20 | Measured |
| Average tool latency per post | 1.41 ms | Measured |

| Time for 20 posts | Before | After | Estimated saving |
|---|---|---|---|
| Tool only (upper limit) | 18.2 min (modeled) | 0.028 s (measured) | 18.2 min (over 99.9%) |
| With checking and fixing | 18.2 min (modeled) | 8.5 min (modeled) | 9.7 min (53.4%) |

The second row is the more realistic one, because someone still has to check the output and fix wrong fields. Neither row includes pasting the post or Claude's response time.

Method and every error: [benchmark results](../../evals/benchmark-results.md). To run it again, from the repository root:

`uv run --frozen --directory projects/mcp-server python ../../evals/benchmark_job_post.py`

## How to run

From this folder:

1. Install: `uv sync`
2. Test: `uv run pytest`
3. Start the server: `uv run python src/server.py`

The server talks over stdin/stdout, so it looks idle until an MCP client connects. Press Ctrl+C to stop it.

### Use it in Claude

In the repository root, copy `.mcp.json.example` to `.mcp.json` and replace both `C:\\Users\\YOUR_USER\\AI-Portfolio-2027` paths with your own folder. Git ignores `.mcp.json`, so your path stays private. The server is listed as `job-post-tracker`. Restart Claude, approve the server if asked, then paste a job post and ask Claude to extract it with `extract_job_post`.

### Try it without an MCP client

1. Run `uv run python src/job_post.py`
2. Paste a job post, such as [the invented sample](tests/samples/invented_job_post.txt), and press Enter.
3. Press Ctrl+Z, then Enter.

## Safety

- You paste the text yourself. The tool has no network code, so it can't scrape a site or open a link.
- Nothing is saved to disk.
- Input is limited to 50,000 characters.
- Tests use invented posts only.

## Known limits

- It uses fixed text rules, so it works best on posts with labels such as `Company:` or `Pay:`.
- It handles tables and chatty, unlabelled posts badly. In the benchmark, the two table posts got 2 of 6 fields each, and the two chatty posts got 1 and 0 of 6.
- In posts without a skills list, it only finds skills in the `KNOWN_SKILLS` list in `src/job_post.py`. That can include skills listed as "nice to have".
- Dates such as `03/04/2027` stay as written, because the day and month are unclear.
- Accuracy on real job posts has not been measured.

## What broke or what I learned

Short postmortem: the first test run had 1 failure out of 25. The test expected no "MCP" skill for a post whose job title was "MCP Engineer". The tool was right and the test was wrong, so the test was corrected.

The benchmark then found 23 wrong fields out of 120. I kept that score instead of adjusting the tool to fit the test posts. Table and unlabelled layouts are the next things to improve.

Use `templates/POSTMORTEM_TEMPLATE.md` for a full write-up.
