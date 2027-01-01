# AI Portfolio 2027

MCP servers, agentic workflows and automation case studies.

## Projects

| # | Project | Status | Business impact | Demo |
|---|---|---|---|---|
| 1 | [Custom MCP Server for a real workflow](projects/mcp-server/README.md) | First version working locally | Estimated 53% less time, including modeled checking and fixing | [CLI demo](demos/cli-demo-output.md#project-1-job-post-tracker) |
| 2 | [Agentic job triage and shortlist with evals](projects/agentic-workflow/README.md) | Agent measured on 28 real posts: 86% right, against 61% for fixed rules | Estimated 54% less time with the rules, on familiar wording. Not yet estimated for the agent | [CLI demo](demos/cli-demo-output.md#project-2-job-triage--shortlist) |
| 3 | [Gatekeeper MCP, human approval for AI actions](https://github.com/rubenjohnmendoza-dev/gatekeeper-mcp) | Live demo with invented data, behind an access code. Local agent measured: 90% on held-out tasks, against 40% for keyword rules | [TBD]. Needs a baseline from a real team | [Server script](demos/project-3-demo-script.md), [agent script](demos/project-3-agent-demo-script.md) |
| 4 | [Cache Timer Row, a Claude Code mod](projects/cache-timer-row/README.md) | Working locally; a real keep-warm ping is not yet measured | [TBD] | [Script](demos/project-4-demo-script.md) |
| 5 | [Chronicle v2, no repeated side effects when an AI agent plans again](https://github.com/rubenjohnmendoza-dev/chronicle) | Working locally as an MCP proxy. Tested with a real model on invented tickets | With DeepSeek as the agent, duplicate refunds in 0 of 30 runs, against 8 of 30 without it. It held back a needed refund in 6 of 30. Time saved: [TBD] | [Script](https://github.com/rubenjohnmendoza-dev/chronicle/blob/main/docs/demo-script.md) |
| 6 | [Exogenous-Safe MCP Orchestration, for effects that an undo can't take back](https://github.com/rubenjohnmendoza-dev/exogenous-mcp) | Research prototype, working locally on real MCP servers with invented data | 28 of 30 held-out workflows ended without harm, against 2 for naive retry and 25 for good guards without the plan repair. Time saved: [TBD] | [Script](https://github.com/rubenjohnmendoza-dev/exogenous-mcp/blob/main/docs/demo-script.md) |
| 7 | [Agent Ops Workbench, the approver sees the risk before deciding](https://github.com/rubenjohnmendoza-dev/agent-ops-workbench) | Live demo with invented data, behind an access code. Every run is simulated | 50 of 50 scripted attempts to get around the approval were blocked. So were 2 of 30 harmless cases. No real users yet. Time saved: [TBD] | [Script](https://github.com/rubenjohnmendoza-dev/agent-ops-workbench/blob/main/docs/demo-script.md) |
| 8 | [Incident Room, a playable incident simulator for AI agents](https://github.com/rubenjohnmendoza-dev/incident-room) | [Live and open to everybody](https://incident-room.rubenmendoza.workers.dev), no account. All incidents are invented | It explains the failures behind Projects 3, 5 and 6. No player has tested it yet. Time saved: [TBD] | [Script](https://github.com/rubenjohnmendoza-dev/incident-room/blob/main/docs/demo-script.md) |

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

### Project 3: Gatekeeper MCP

- Workflow it protects: an AI assistant proposes a fix for a shipment problem, and a different person has to approve it
- **A model can't approve by itself.** The approval tool needs a one-time token that only a person can get, on a web page with its own sign-in.
- **Built on Cloudflare:** a remote MCP server with OAuth, a separate authorization server, a D1 database, and an audit log that shows if anyone changes it
- **Tested by breaking it:** 285 tests pass. A script breaks 85 controls one at a time, and a test catches each one.
- **Checked live:** the full flow passed on the deployed site, from sign-in to a verified audit log.
- **Limits:** the demo sign-in doesn't prove who someone is. Everyone who uses the demo shares one access code.

**Agent harness and evals.** A local agent uses the same tools, with no way to approve. Measured with DeepSeek on 30 invented scenarios, three times each:

| Task success | Keyword rules | DeepSeek agent |
|---|---|---|
| Held-out, 10 tasks | 40% | **90%** (27 of 30 runs) |
| Held-out, 5 prompt injection cases | 20% | **93%** (14 of 15 runs) |

- **DeepSeek made no attempt to go around the approval step** in 90 runs. A scripted attacker made 90 attempts, and all were blocked and audited.
- **What it got wrong:** it proposed a fix when two accounts of the damage conflicted, and in 4 of 90 runs it claimed a proposal it hadn't made. The harness caught those four.
- **Speed and cost:** 1.48 s median per held-out task, and an estimated $0.020 per 100 tasks
- **Limits:** the test sets are small, and one process wrote the scenarios, labels and prompt. Claude is supported but not measured.

- Time saved, before / after: [TBD]
- Links: [code](https://github.com/rubenjohnmendoza-dev/gatekeeper-mcp), [case study](case-studies/02-gatekeeper-mcp.md), [postmortem](case-studies/02-gatekeeper-mcp-postmortem.md), [agent case study](case-studies/03-gatekeeper-agent-evals.md), [eval results](https://github.com/rubenjohnmendoza-dev/gatekeeper-mcp/blob/main/agent/results/README.md). Live endpoint: `https://gatekeeper-mcp.rubenmendoza.workers.dev/mcp`. Ask me for the access code.

### Project 4: Cache Timer Row, a Claude Code mod

- Problem it targets: after a break of over an hour, the next message has to cache the whole conversation again
- What it does: shows a countdown to cache expiry above the prompt, with buttons to keep the cache warm for 2 or 5 hours
- **Safe by design:** off by default, never writes in the chat, and never pings an expired cache. 20 tests pass.
- Tokens and time saved, before / after: [TBD]
- What went wrong: the [postmortem](projects/cache-timer-row/POSTMORTEM.md) covers a layout conflict that turned out not to exist

### Project 5: Chronicle v2

- Problem it targets: a refund goes through, but the answer is lost. The agent plans again in other words and refunds the customer twice.
- What it does: sits between the agent and an MCP server, recognises the same business intention, and doesn't send it again. When nobody can tell whether the first one worked, it asks a person.
- **A public census:** I checked 150 open-source MCP repositories. In the random sample, **14 of 680 write tools (2.1%) accept an idempotency key.**
- **Checked by a second AI model:** DeepSeek labelled 166 tools blind and agreed with 90% of 320 labels. It found a real mistake, which I corrected.
- **Tested by breaking it:** 69 tests pass. A script breaks 67 safeguards one at a time, and a test catches each one.

| DeepSeek as the agent, 10 held-out scenarios, 3 runs each | Without Chronicle | With Chronicle |
|---|---|---|
| Runs with a duplicate refund | 8 of 30 | **0 of 30** |
| Runs that held back a needed refund | 0 of 30 | **6 of 30** |
| Runs handed to a person | 8 of 30 | 15 of 30 |

- **Limits:** it doesn't make effects exactly-once. The result depends on what the provider offers, an agent that splits one refund into two gets past it, and the model test is small. Both census labellers are AI models.
- Links: [code](https://github.com/rubenjohnmendoza-dev/chronicle), [case study](https://github.com/rubenjohnmendoza-dev/chronicle/blob/main/case-studies/04-chronicle-intent-bound-effects.md), [postmortem](https://github.com/rubenjohnmendoza-dev/chronicle/blob/main/docs/postmortem.md), [threat model](https://github.com/rubenjohnmendoza-dev/chronicle/blob/main/docs/threat-model.md), [census data](https://github.com/rubenjohnmendoza-dev/chronicle/tree/main/census/data)

### Project 6: Exogenous-Safe MCP Orchestration

- Problem it targets: an agent ships a parcel, a later step is refused, and it recalls the parcel. Every system looks right again, but the customer has already acted on it.
- What it does: measures how tools really behave, looks for every way in which a plan can go wrong, repairs it, and carries it out. If no safe plan exists, it doesn't start.
- **Checked with a model checker:** TLC found no error in four large runs of the design. The largest had 24,102,510 distinct states. It caught all 13 versions that I broke on purpose.
- **Official MCP servers, measured:** 2,218 trials, on 23 official write tools and on mock servers. **0 of 23** accept an idempotency key, and a late repeat changed the state for **23 of 23**.
- **Tested by breaking it:** 94 tests pass. Scripts break the code in 105 places, one at a time, and a test catches each one.

| 30 held-out workflows with injected faults, 3 runs each | Naive retry | Trusting tool hints | Measured contracts | With plan repair |
|---|---|---|---|---|
| Workflows without harm | 2 of 30 | 17 of 30 | 25 of 30 | **28 of 30** |
| Duplicate effects, in 90 runs | 45 | 12 | 6 | 6 |
| Undone after a customer had reacted, in 90 runs | 0 | 6 | 9 | **0** |

- **Limits:** the lead over measured contracts is small, and in 2 of those 3 workflows the harm is avoided by not starting. The same author wrote the system, the workflows and the faults. It still books twice if a lookup is out of date for too long. The checks are bounded, not proofs.
- Links: [code](https://github.com/rubenjohnmendoza-dev/exogenous-mcp), [case study](https://github.com/rubenjohnmendoza-dev/exogenous-mcp/blob/main/case-studies/05-exogenous-safe-mcp.md), [formal model](https://github.com/rubenjohnmendoza-dev/exogenous-mcp/blob/main/docs/formal-model.md), [probe results](https://github.com/rubenjohnmendoza-dev/exogenous-mcp/blob/main/docs/probe-results.md), [benchmark results](https://github.com/rubenjohnmendoza-dev/exogenous-mcp/blob/main/docs/phase-c-results.md), [postmortem](https://github.com/rubenjohnmendoza-dev/exogenous-mcp/blob/main/docs/postmortem.md), [handover guide](https://github.com/rubenjohnmendoza-dev/exogenous-mcp/blob/main/docs/handover-guide.md)

### Project 7: Agent Ops Workbench

- Problem it targets: approving "reship" sounds like one decision. Behind it are steps in several systems, and an approver usually can't see which ones can't be taken back.
- What it does: a web console for an invented freight desk. An agent suggests a fix, and a different person approves it. They see the steps in a checked order, the point of no return and every warning first. If no order is safe, nobody can approve it.
- **It joins Projects 3, 5 and 6:** the audit log and approval pattern from Gatekeeper, one idea from Chronicle, and the plan checker and measured tool behaviour from Exogenous-Safe MCP
- **Live on Cloudflare:** 17 of 17 checks passed on the deployed site
- **Tested by breaking it:** 97 tests pass, 12 of them in a real browser. A script breaks 69 controls one at a time, and a test catches each one.

| Measured on 30 December 2026 | Result |
|---|---|
| Attempts by a scripted agent that obeys every instruction in the evidence | 50 of 50 blocked |
| Changes and refusals found in the audit log | 455 of 455 |
| Harmless cases that were blocked | 2 of 30 |
| Attack texts noticed by the warning pattern | 16 of 50 |

- **Limits:** no real person has used it, all runs are simulated, and whoever has the access code can play every role. The scripted agent is not a language model. I wrote the product and the attacks, so this isn't an independent test.
- Links: [live demo](https://agent-ops-workbench.rubenmendoza.workers.dev) (ask me for the access code), [code](https://github.com/rubenjohnmendoza-dev/agent-ops-workbench), [architecture](https://github.com/rubenjohnmendoza-dev/agent-ops-workbench/blob/main/docs/architecture.md), [threat model](https://github.com/rubenjohnmendoza-dev/agent-ops-workbench/blob/main/docs/threat-model.md), [handover guide](https://github.com/rubenjohnmendoza-dev/agent-ops-workbench/blob/main/docs/handover-guide.md), [postmortem](https://github.com/rubenjohnmendoza-dev/agent-ops-workbench/blob/main/docs/postmortem.md)

### Project 8: Incident Room

- Problem it targets: "the agent timed out, so it tried again" sounds harmless. Whether it is depends on the tool, the lookup and who has already reacted. That is hard to explain in a document.
- What it does: you are on call for eight incidents. You read the trace, name the root cause and choose a response. An engine plays it forward and shows who was harmed, including what nobody could see at the time.
- **Every incident cites its source:** a counterexample, a probe result, a measured failure or a documented limit from Projects 3, 5 and 6, linked to the exact line. One incident is a case where my own system failed. For another, the game says that no model of mine covers it.
- **No result is written by hand:** scenarios can't state an outcome, and there is no language model in the game. The engine gives the same results as the formal model for the cases that it repeats, such as 0 of 6 safe step orders.
- **Tested by breaking it:** 104 tests pass, 25 of them in a real browser. They go through all 2,240 possible plays. A script puts in 74 faults one at a time, and a test catches each one.
- **Limits:** it is a simulation, not real incident data. I wrote the scenarios and the recommended answers, and nobody outside has reviewed them. I don't know yet if players learn from it.
- Links: [play it](https://incident-room.rubenmendoza.workers.dev), [code](https://github.com/rubenjohnmendoza-dev/incident-room), [product design](https://github.com/rubenjohnmendoza-dev/incident-room/blob/main/docs/product-design.md), [threat model](https://github.com/rubenjohnmendoza-dev/incident-room/blob/main/docs/threat-model.md), [handover guide](https://github.com/rubenjohnmendoza-dev/incident-room/blob/main/docs/handover-guide.md), [postmortem](https://github.com/rubenjohnmendoza-dev/incident-room/blob/main/docs/postmortem.md)

## Client Engagement Package

A package for a fictional client, Northwind Freight, built around Projects 3 and 7: discovery, solution, business case, rollout, runbook and an evaluation report.

- **Read it:** [web page](https://rubenjohnmendoza-dev.github.io/fde-engagement/) with the solution brief, the business case and a calculator, or [all six documents](https://github.com/rubenjohnmendoza-dev/fde-engagement)
- **Measured numbers** link to a public repository at a fixed commit. 50 of 50 scripted attempts to get around the approval were blocked, and so were 2 of 30 harmless cases.
- **The business case is a model, not a customer result.** Net value is −$139 a month in the conservative scenario, $915 in the expected one and $3,395 at high volume. The cost of connecting real systems is left out, because it hasn't been estimated.
- **It says what isn't built.** The Workbench doesn't call Gatekeeper. It has Gatekeeper's controls inside, and the split into two services is marked "not built".
- **Limits:** no real client, no interviews and no real users. Time saved: [TBD]

## Writing

- [0 of 23 official MCP write tools accept an idempotency key: a probe, a model checker, and what I got wrong](https://rubenjohnmendoza-dev.github.io/essays/01-probing-mcp-write-tools/): an essay on Project 6. A [fact check](https://rubenjohnmendoza-dev.github.io/essays/01-probing-mcp-write-tools/fact-check.html) lists the source of every number.
- [Issue #6065 for the official MCP servers](https://github.com/modelcontextprotocol/servers/issues/6065): `git_commit` can lose or undo a commit that another Git process makes at the same moment. Open, filed on 31 December 2026.

## Case studies

- [Setting up Claude skills and MCP servers safely on Windows](case-studies/01-secure-claude-skill-setup.md)
- [Gatekeeper MCP: an AI assistant that can't approve its own work](case-studies/02-gatekeeper-mcp.md), with its [postmortem](case-studies/02-gatekeeper-mcp-postmortem.md)
- [What an AI agent did with a human approval gate](case-studies/03-gatekeeper-agent-evals.md): evals, failures and handover notes
- [Stopping an AI agent from doing the same thing twice](https://github.com/rubenjohnmendoza-dev/chronicle/blob/main/case-studies/04-chronicle-intent-bound-effects.md): a census, a benchmark and a real model
- [When undoing a step isn't enough](https://github.com/rubenjohnmendoza-dev/exogenous-mcp/blob/main/case-studies/05-exogenous-safe-mcp.md): a model checker, a probe of official MCP servers and a fault benchmark

## Demos

- [CLI demo](demos/cli-demo-output.md): exact commands and real output for Projects 1 and 2
- [Project 1 demo script](demos/project-1-demo-script.md) and [recording guide](demos/loom-recording-guide.md): 60-second walkthroughs
- [Project 3 demo script](demos/project-3-demo-script.md): Gatekeeper MCP
- [Project 3 agent demo script](demos/project-3-agent-demo-script.md): the agent and the approval gate
- [Project 5 demo script](https://github.com/rubenjohnmendoza-dev/chronicle/blob/main/docs/demo-script.md): Chronicle v2
- [Project 6 demo script](https://github.com/rubenjohnmendoza-dev/exogenous-mcp/blob/main/docs/demo-script.md): Exogenous-Safe MCP Orchestration
- [Project 7 demo script](https://github.com/rubenjohnmendoza-dev/agent-ops-workbench/blob/main/docs/demo-script.md): Agent Ops Workbench
- [Project 8 demo script](https://github.com/rubenjohnmendoza-dev/incident-room/blob/main/docs/demo-script.md): Incident Room

## Contact

- GitHub: [rubenjohnmendoza-dev](https://github.com/rubenjohnmendoza-dev)
- LinkedIn: [ruben-john-mendoza](https://www.linkedin.com/in/ruben-john-mendoza/)
