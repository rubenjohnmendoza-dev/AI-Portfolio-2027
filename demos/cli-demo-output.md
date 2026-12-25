# CLI demo

Real output from both projects, captured on 25 December 2026. Every job post, company and pay figure is invented.

Run each command from the repository root. You need [uv](https://docs.astral.sh/uv/), which installs Python 3.13 if it's missing. The commands are for PowerShell.

## Project 1: Job Post Tracker

Turns the text of a job post into six fields. Claude calls the same code through the `extract_job_post` MCP tool.

**Input:** [invented_job_post.txt](../projects/mcp-server/tests/samples/invented_job_post.txt)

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

**Command:**

```powershell
Get-Content projects/mcp-server/tests/samples/invented_job_post.txt | uv run --frozen --directory projects/mcp-server python src/job_post.py
```

**Output:**

```json
{
  "role": "AI Automation Engineer",
  "company": "Example Harbor Labs (invented)",
  "pay": "USD 25 - 35 per hour",
  "key_skills": [
    "Python",
    "MCP servers",
    "Git and GitHub",
    "SQL",
    "Docker"
  ],
  "deadline": "2027-01-31",
  "source_link": "https://example.com/jobs/ai-automation-engineer"
}
```

Kubernetes is left out because it was only nice to have.

**Measured on 20 invented posts:** 80.8% of fields right, with 1.41 ms average tool latency. It struggles with tables and chatty posts. See [every error](../evals/benchmark-results.md).

## Project 2: Job Triage & Shortlist

Sorts a batch of posts into shortlist, review and reject, with reasons. This demo uses the fixed rules, which call no AI model.

**Input:** [42 invented posts](../projects/agentic-workflow/data/eval_posts.jsonl)

**Command:**

```powershell
uv run --frozen --directory projects/agentic-workflow python src/triage.py data/eval_posts.jsonl --today 2027-01-04
```

**Output,** shortened to the first two posts in each group:

```text
# Job shortlist

42 posts, triaged as of 2027-01-04.

## Shortlist (15)

1. **AI Automation Engineer**, Example Lark Payroll (`d01`), score 100
   - Why: Fully remote. The title matches the target roles. Matching skills: LLMs, Workflow automation, Python, APIs.
   - Pay: USD 30 - 38 per hour. Deadline: 2027-02-08. Link: https://example.com/jobs/lark
2. **MCP Engineer**, Example Moss Analytics (`d02`), score 100
   - Why: Fully remote. The title matches the target roles. Matching skills: MCP, Evals and observability, Python, JavaScript.
   - Pay: $4,500 to $5,500 per month. Deadline: 2027-02-15. Link: https://example.com/jobs/moss
...

## Needs your decision (14)

1. **LLM Engineer**, Example Dune Freight (`d06`), score 90
   - Why: Remote, but only for people in certain places. The title matches the target roles. Matching skills: LLMs, Evals and observability, Python.
   - Pay: £55,000 - £64,000 per year. Deadline: 2027-02-18. Link: https://example.com/jobs/dune
2. **AI Automation Engineer**, Example Canyon Insurance (`t06`), score 90
   - Why: Remote, but only for people in certain places. The title matches the target roles. Matching skills: LLMs, Workflow automation, Python.
   - Pay: $90,000 - $105,000 per year. Deadline: 2027-03-10. Link: https://example.com/jobs/canyon
...

## Rejected (13)

1. **AI Workflow Engineer**, Example Heron Travel (`d11`), score 90
   - Why: Closed on 2026-12-18. Fully remote. The title matches the target roles. Matching skills: LLMs, Workflow automation, Python.
2. **Agentic Workflow Engineer**, Example Rowan Parcels (`v17`), score 90
   - Why: Closed on 2026-12-30. Fully remote. The title matches the target roles. Matching skills: MCP, LLMs, Python.
...
```

The [full output](../projects/agentic-workflow/results/sample-shortlist.md) has all 42 posts.

**Measured on 18 new invented posts:** 89% of decisions right and 100% shortlist recall. Shortlist precision was 86%, below the 90% target. On 24 harder posts, accuracy fell to 33%. A Claude agent has been added but not measured yet. See the [eval plan](../projects/agentic-workflow/eval-plan.md).

## Tests

```powershell
uv run --frozen --directory projects/mcp-server pytest -q
```

```text
.........................                                                [100%]
25 passed in 1.09s
```

```powershell
uv run --frozen --directory projects/agentic-workflow pytest -q
```

```text
......................................................................   [100%]
70 passed in 3.31s
```

Time saved is left out here because it is a modeled estimate, not something these commands measure.
