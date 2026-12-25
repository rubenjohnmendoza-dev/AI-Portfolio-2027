# AI Portfolio 2027

MCP servers, agentic workflows and automation case studies.

## Projects

| # | Project | Status | Business impact | Demo |
|---|---|---|---|---|
| 1 | [Custom MCP Server for a real workflow](projects/mcp-server/README.md) | First version working locally | Estimated 53% less time, including modeled checking and fixing | [CLI demo](demos/cli-demo-output.md#project-1-job-post-tracker) |
| 2 | [Agentic job triage and shortlist with evals](projects/agentic-workflow/README.md) | Claude agent built, not yet measured. Fixed rules work only on familiar wording | Estimated 54% less time with the rules, on familiar wording | [CLI demo](demos/cli-demo-output.md#project-2-job-triage--shortlist) |

### Project 1: Custom MCP Server for a real workflow

- Workflow it supports: turning pasted job posts into structured data for a job tracker
- What it does: `extract_job_post` returns the role, company, pay, key skills, deadline and source link as JSON
- Measured on 20 invented posts: 80.8% field accuracy, 1.41 ms average tool latency
- Estimated time for 20 posts, before / after: 18.2 min / 8.5 min with modeled checking and fixing (53.4% saved). Tool time alone is 0.028 s, an upper limit of over 99.9% saved.
- The manual baseline is estimated from text length, not measured with a stopwatch. See the [benchmark results](evals/benchmark-results.md).

### Project 2: Agentic job triage and shortlist with evals

- Workflow it automates: sorting job posts into shortlist, review and reject, with a reason for each
- Two ways to run it: a Claude agent with tools and checked decisions, and fixed rules as the fallback. A mock mode runs the agent without an API key.
- Claude agent: 37 offline tests pass, but its accuracy, latency and cost **haven't been measured yet**
- Fixed rules on 18 new invented posts: 89% decision accuracy (target 80%), 86% shortlist precision (target 90%, missed), 100% recall (target 80%), and no good fits rejected or poor fits shortlisted
- Fixed rules on 24 harder posts: **33% decision accuracy**, no better than always giving the same answer, with 5 serious misses. This shows why a model is worth testing.
- Runtime of the fixed rules: 0.34 ms per post on average
- Estimated time for the first 42 posts with the rules, before / after: 24.8 min / 11.4 min (54% saved). This is modeled from text length, not measured with a stopwatch.

## Case studies

- [Setting up Claude skills and MCP servers safely on Windows](case-studies/01-secure-claude-skill-setup.md)

## Demos

- [CLI demo](demos/cli-demo-output.md): exact commands and real output for both projects
- [Project 1 demo script](demos/project-1-demo-script.md) and [recording guide](demos/loom-recording-guide.md): 60-second walkthroughs

## Contact

- GitHub: [rubenjohnmendoza-dev](https://github.com/rubenjohnmendoza-dev)
- LinkedIn: [ruben-john-mendoza](https://www.linkedin.com/in/ruben-john-mendoza/)
