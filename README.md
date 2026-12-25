# AI Portfolio 2027

MCP servers, agentic workflows and automation case studies.

## Projects

| # | Project | Status | Business impact | Demo |
|---|---|---|---|---|
| 1 | [Custom MCP Server for a real workflow](projects/mcp-server/README.md) | First version working locally | Estimated 53% less time, including modeled checking and fixing | [TBD] |
| 2 | [Agentic job triage and shortlist with evals](projects/agentic-workflow/README.md) | First version working locally, below its accuracy target | Estimated 49% less time | [TBD] |
| 3 | Forward-deployed case study based on my BPO automation work | Planned | [TBD] | [TBD] |

### Project 1: Custom MCP Server for a real workflow

- Workflow it supports: turning pasted job posts into structured data for a job tracker
- What it does: `extract_job_post` returns the role, company, pay, key skills, deadline and source link as JSON
- Measured on 20 invented posts: 80.8% field accuracy, 1.41 ms average tool latency
- Estimated time for 20 posts, before / after: 18.2 min / 8.5 min with modeled checking and fixing (53.4% saved). Tool time alone is 0.028 s, an upper limit of over 99.9% saved.
- The manual baseline is estimated from text length, not measured with a stopwatch. See the [benchmark results](evals/benchmark-results.md).

### Project 2: Agentic job triage and shortlist with evals

- Workflow it automates: sorting job posts into shortlist, review and reject, with a reason for each
- Eval results on 12 invented test posts: 75% decision accuracy (target 80%), 75% precision, 75% recall, and no good fits rejected or poor fits shortlisted
- Runtime: 0.33 ms per post on average. It uses fixed rules and calls no AI model.
- Estimated time for 24 posts, before / after: 14.2 min / 7.2 min (49% saved). This is modeled from text length, not measured with a stopwatch.

### Project 3: Forward-deployed case study based on my BPO automation work

- Problem: [TBD]
- Results: [TBD]
- Employer and client details cleared for sharing: [TBD]
- Write-up: [TBD], in `case-studies/`

## Case studies

- [Setting up Claude skills and MCP servers safely on Windows](case-studies/01-secure-claude-skill-setup.md) (draft)

## Contact

- GitHub: [rubenjohnmendoza-dev](https://github.com/rubenjohnmendoza-dev)
- LinkedIn: [TBD]
- Email: [TBD]
