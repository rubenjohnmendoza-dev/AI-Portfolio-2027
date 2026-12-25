# 60-second demo: Job Post Tracker

Everything on screen is invented data.

## Before you record

1. Open the workspace in Claude and check that the `job-post-tracker` server is connected.
2. Open PowerShell in the repository root and make the text large.
3. Open [benchmark-results.md](../evals/benchmark-results.md) at the Summary table.
4. Copy the sample post below.
5. Close other tabs, notifications and anything that shows your name, email or folder path. The PowerShell prompt shows your Windows username, so hide it first:

   ```powershell
   function prompt { "> " }; Clear-Host
   ```

## Sample post (invented)

The same text is in `projects/mcp-server/tests/samples/invented_job_post.txt`.

```text
Role: AI Automation Engineer
Company: Example Harbor Labs (invented)
Pay: USD 25 - 35 per hour
Location: Remote

About the job:
You will build small tools that remove repetitive work for our support team.

Key skills:
- Python
- MCP servers
- Git and GitHub
- At least 1 year of experience with SQL and Docker

Nice to have:
- Kubernetes

Deadline: January 31, 2027
Apply here: https://example.com/jobs/ai-automation-engineer
```

## Script

| Time | Show | Say |
|---|---|---|
| 0–10s | The sample post | "Every job post has a different layout. Tracking them means finding and retyping the same six details each time." |
| 10–35s | In Claude, type `Use extract_job_post on this post:` and paste the sample. Show the tool call and the JSON. | "I built an MCP server with one main tool. Claude sends it the post, and it returns six fields. It left out Kubernetes, because that was only nice to have." |
| 35–55s | The Summary table in the benchmark results | "On 20 invented posts it got 80.8% of fields right. I estimate about 53% less time, including checking and fixing. That baseline is modeled, not timed with a stopwatch." |
| 55–60s | The "Every error" table | "It struggles with tables and chatty posts, and every error is listed here." |

## Expected result

```json
{
  "role": "AI Automation Engineer",
  "company": "Example Harbor Labs (invented)",
  "pay": "USD 25 - 35 per hour",
  "key_skills": ["Python", "MCP servers", "Git and GitHub", "SQL", "Docker"],
  "deadline": "2027-01-31",
  "source_link": "https://example.com/jobs/ai-automation-engineer"
}
```

## Backup: run it without Claude

From the repository root:

```powershell
Get-Content projects/mcp-server/tests/samples/invented_job_post.txt | uv run --frozen --directory projects/mcp-server python src/job_post.py
```

To show the tests passing:

```powershell
uv run --frozen --directory projects/mcp-server pytest -q
```

Don't rerun the benchmark just before recording. It overwrites the results file, and the latency changes slightly each time.
