# AI Portfolio 2027

MCP servers, agentic workflows and automation case studies.

## Projects

| # | Project | Status | Business impact | Demo |
|---|---|---|---|---|
| 1 | [Custom MCP Server for a real workflow](projects/mcp-server/README.md) | First version working locally | Estimated 53% less time, including modeled checking and fixing | [CLI demo](demos/cli-demo-output.md#project-1-job-post-tracker) |
| 2 | [Agentic job triage and shortlist with evals](projects/agentic-workflow/README.md) | Agent measured on 28 real posts: 86% right, against 61% for fixed rules | Estimated 54% less time with the rules, on familiar wording. Not yet estimated for the agent | [CLI demo](demos/cli-demo-output.md#project-2-job-triage--shortlist) |
| 3 | [Cache Timer Row, a Claude Code mod](projects/cache-timer-row/README.md) | Working locally; a real keep-warm ping is not yet measured | [TBD] | [Script](demos/project-3-demo-script.md) |

### Project 1: Custom MCP Server for a real workflow

- Workflow it supports: turning pasted job posts into structured data for a job tracker
- What it does: `extract_job_post` returns the role, company, pay, key skills, deadline and source link as JSON
- Measured on 20 invented posts: 80.8% field accuracy, 1.41 ms average tool latency
- Estimated time for 20 posts, before / after: 18.2 min / 8.5 min with modeled checking and fixing (53.4% saved). Tool time alone is 0.028 s, an upper limit of over 99.9% saved.
- The manual baseline is estimated from text length, not measured with a stopwatch. See the [benchmark results](evals/benchmark-results.md).

### Project 2: Agentic job triage and shortlist with evals

- Workflow it automates: sorting job posts into shortlist, review and reject, with a reason and quotes for each
- **Works with more than one vendor:** the same agent runs on DeepSeek or Claude, or falls back to fixed rules. Only DeepSeek has been measured.
- **Guardrails in code:** strict schema, a check that every quote is in the post, capped retries, a hard $0.50 budget and a trace for every post. 135 offline tests pass, or 160 with Project 1.

| Decision accuracy | Fixed rules | DeepSeek agent |
|---|---|---|
| 18 easier invented posts | 89% | 100% |
| 24 harder adversarial posts | 33% | 100% |
| 28 real public posts | 61% | **86%** |

- **On real posts:** 100% shortlist recall and no critical errors, but 67% shortlist precision (4 of 6), below the 90% target
- **Speed and cost on real posts:** 1.44 s median per post, and an estimated $0.033 per 100 posts. The full run of 70 posts across all three sets cost an estimated $0.019.
- **Limits:** the real posts were labelled in this repository with a [documented rubric](evals/datasets/public-job-posts/README.md), not by an external panel. Always answering "review" would score 61% on them.
- Estimated time for 42 invented posts with the rules, before / after: 24.8 min / 11.4 min (54% saved). This is modeled from text length, not measured with a stopwatch.

### Project 3: Cache Timer Row, a Claude Code mod

- Problem it targets: after a break of over an hour, the next message has to cache the whole conversation again
- What it does: shows a countdown to cache expiry above the prompt, with buttons to keep the cache warm for 2 or 5 hours
- **Safe by design:** off by default, never writes in the chat, and never pings an expired cache. 20 tests pass.
- Tokens and time saved, before / after: [TBD]
- What went wrong: the [postmortem](projects/cache-timer-row/POSTMORTEM.md) covers a layout conflict that turned out not to exist

## Case studies

- [Setting up Claude skills and MCP servers safely on Windows](case-studies/01-secure-claude-skill-setup.md)

## Demos

- [CLI demo](demos/cli-demo-output.md): exact commands and real output for Projects 1 and 2
- [Project 1 demo script](demos/project-1-demo-script.md) and [recording guide](demos/loom-recording-guide.md): 60-second walkthroughs

## Contact

- GitHub: [rubenjohnmendoza-dev](https://github.com/rubenjohnmendoza-dev)
- LinkedIn: [ruben-john-mendoza](https://www.linkedin.com/in/ruben-john-mendoza/)
