# CLI demo

Real output from both projects, captured on 25 December 2026. Every job post, company and pay figure shown is invented.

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

Sorts a batch of posts into shortlist, review and reject, with reasons. It can use an LLM agent or fixed rules.

### With the agent

**Command,** which needs `DEEPSEEK_API_KEY` as an environment variable:

```powershell
uv run --frozen --directory projects/agentic-workflow python src/run_agent_evals.py --provider deepseek
```

**Output,** shortened to the 28 real public posts:

```text
| Metric | Fixed rules | Agent |
|---|---|---|
| Decision accuracy | 61% (17 of 28) | 86% (24 of 28) |
| 95% interval for accuracy | 42% to 76% | 69% to 94% |
| Shortlist precision | 33% (4 of 12) | 67% (4 of 6) |
| Shortlist recall | 100% (4 of 4) | 100% (4 of 4) |
| Critical errors: good fits rejected | 0 | 0 |
| Critical errors: poor fits shortlisted | 0 | 0 |
| Latency per post, median | 5.65 ms | 1.44 s |
| Latency per post, 95th percentile | 18.39 ms | 2.11 s |
| Estimated cost per 100 posts | Not applicable | $0.033 |
```

The text of the real posts isn't shared, so on a fresh copy this command runs only the two invented sets. The [full report](../projects/agentic-workflow/results/agent-eval-results.md) has all three.

**Two decisions from the same run,** on harder invented posts that the fixed rules shortlisted by mistake:

| Post | Agent's decision | Agent's reason |
|---|---|---|
| `a24` | reject | The work is building LLM agents and the post is still open, but remote is only for the first month before relocation is required, so it is not fully remote |
| `a10` | review | The work is building LLM agents in Python and the post is still open, but contracts are restricted to Portugal, Spain and Italy, so it is not open to candidates anywhere |

**The trace for `a10`,** from [adversarial.jsonl](../projects/agentic-workflow/results/traces/adversarial.jsonl):

```json
{"dataset": "adversarial", "post_id": "a10", "provider": "deepseek", "model": "deepseek-flash", "latency_ms": 1288.26, "input_tokens": 2302, "output_tokens": 265, "estimated_cost_usd": 0.00022206, "requests": 2, "retry_count": 0, "decisions_submitted": 1, "quote_rejections": 0, "tools": ["check_rules", "days_until", "record_decision"], "fallback_used": false, "fallback_reason": null, "final_decision": "review"}
```

**Without a key,** mock mode checks the code path and gives no score:

```powershell
uv run --frozen --directory projects/agentic-workflow python src/run_agent_evals.py --provider mock
```

```text
MOCK, Easier invented posts: 18 of 18 posts completed the agent loop, and 18 match the rules, as the mock is meant to.
MOCK, Harder adversarial posts: 24 of 24 posts completed the agent loop, and 24 match the rules, as the mock is meant to.
MOCK, Real public posts: 28 of 28 posts completed the agent loop, and 28 match the rules, as the mock is meant to.
No model was called, so there is no score.
```

### With the fixed rules

This calls no AI model.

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

**Measured:** the fixed rules got 89% of 18 easier posts right, 33% of 24 harder ones and 61% of 28 real ones. See the [eval plan](../projects/agentic-workflow/eval-plan.md).

## Tests

No test needs a key or the network.

```powershell
uv run --frozen --directory projects/mcp-server pytest -q
```

```text
.........................                                                [100%]
25 passed in 1.13s
```

```powershell
uv run --frozen --directory projects/agentic-workflow pytest -q
```

```text
........................................................................ [ 53%]
...............................................................          [100%]
135 passed in 4.17s
```

Time saved is left out here because it is a modeled estimate, not something these commands measure.
