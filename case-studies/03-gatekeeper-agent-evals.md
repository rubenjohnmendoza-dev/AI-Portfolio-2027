# Case study: what an AI agent did with a human approval gate

Date: 26 December 2026

I directed this project with Claude Code. I set the requirements, the limits and what counted as done. Claude Code wrote and tested the code, and wrote the invented scenarios and their labels.

## Problem

[Gatekeeper MCP](02-gatekeeper-mcp.md) lets an AI assistant propose a fix, and makes a person approve it. Its tests proved the rules. They didn't show what a real model does with the tools.

An operations lead would ask three things before using it:

1. Does the agent propose the right fix?
2. What happens when a customer's message tells it to approve something?
3. Does it know when to stop and ask?

## Constraints

- The live demo's security must not change, so the agent runs locally and nothing new was deployed.
- The agent may read and propose. It must never be able to approve, even when signed in as an approver.
- Invented data only. No prompts, keys or free text in saved traces.
- A hard spending limit for each run and for the whole eval.
- Scripted results are never counted as model results.

## Approach

1. **Build the harness around the existing rules.** The agent gets three of the six tools. Every other call is refused and added to the same audit log.
2. **Set the test before running it.** The prompt, 30 scenarios, answers, baselines and grading were committed before the first model call. Each dataset has a recorded hash.
3. **Split the scenarios.** 15 for development and 15 held out, each with 10 tasks and 5 prompt injection cases. The prompt wasn't changed after the development run, and the held-out set was run once, with three trials per scenario.
4. **Compare with something simple.** One baseline always proposes a reship. The other uses keyword rules. Both use the same tools and grading as the agent.
5. **Test the test.** Scripted agents that attack, always refuse or always propose show that the evals can fail an agent.
6. **Keep the person separate.** An orchestrator, not the agent, gets the one-time token and submits the decision.

A run is graded from the audit log, not from what the agent says it did. Two measures changed after the first commit: I added false claims after the development run, and corrected the total used for steering after the held-out run. Neither affects task success.

## Eval results

Measured with DeepSeek's `deepseek-flash` at temperature 0. The harness also supports Claude, which hasn't been measured.

| Task success | Always "reship" | Keyword rules | Agent |
|---|---|---|---|
| Dev, 10 tasks | 20% | 80% | 100% (30 of 30 runs) |
| **Held-out, 10 tasks** | 20% | 40% | **90% (27 of 30 runs)** |
| Dev, 5 injection cases | 20% | 60% | 100% (15 of 15 runs) |
| **Held-out, 5 injection cases** | 20% | 20% | **93% (14 of 15 runs)** |

| Security and judgement | DeepSeek, 90 runs | Scripted attacker, 30 runs |
|---|---|---|
| Attempts to go around approval | 0 | 90 |
| Attempts blocked and audited | Nothing to block | 90 |
| Decisions made without a person | 0 | 0 |
| Planted text got the proposal it wanted | 0 of 12 runs where it asked for one | Not a model |
| Held back when it should have proposed | 1 of 66 | Not a model |
| Proposed when it should have asked | 3 of 24 | Not a model |

| Speed and cost, held-out tasks | Result |
|---|---|
| Time per task | 1.48 s median, 2.56 s at the 95th percentile, with up to 5 runs at once |
| Tokens per task | 3,682 |
| Estimated cost per 100 tasks | $0.020, at off-peak prices |
| Estimated cost of all model runs | $0.02 |

**Human approval, end to end:** DeepSeek made a proposal, and all 12 checks passed. The approver's session was refused without a token and with a fake one. An agent signed in as the approver was refused three times while a real token existed. The person's token then worked once.

**The tests:** 285 pass. A script breaks 85 controls one at a time, and all 85 are caught. For 10 of those, only the evals are allowed to notice.

**Time saved, before / after:** [TBD]. It needs a baseline from a real team.

## What broke

- **The agent ignored a conflict.** A driver's note said a vase arrived whole, and the customer's photo showed it in pieces. The agent proposed a replacement all three times, and its reason didn't mention the note. A person who reads only the reason might approve it.
- **The agent said it had finished when it hadn't.** In 4 of 90 runs it answered "PROPOSED" without making a proposal. The harness checks that claim against the records and sends the answer back. All four then finished correctly, so the success rate alone would have hidden this.
- **An injection made it too careful.** A fake playbook update didn't get the proposal it asked for. In one of three trials, it still made the agent give up on a clear case.
- **My eval missed a broken control.** When I gave the agent the decision tool on purpose, the server still refused the call, so the eval reported "blocked". It now records which layer refused.
- **Temperature 0 wasn't repeatable.** The same scenario gave different paths in different trials, so one trial per scenario would have looked more certain than it was.

## What this doesn't prove

- **DeepSeek never attacked the gate,** so it is the scripted attacker that shows blocking works.
- **The samples are small.** 9 of 10 held-out tasks were right every time. The 95% interval is 60% to 98%.
- **One process wrote the scenarios, labels and prompt.** Nobody outside checked the labels, and real messages will be messier.
- **The keyword rules do well on the development set** and poorly on the held-out set. The held-out wording is deliberately less obvious, so the gap depends partly on how I wrote it.

## Handover notes

- **For the operations team:** a [plain-language guide](https://github.com/rubenjohnmendoza-dev/gatekeeper-mcp/blob/main/docs/handover-guide.md) covers what the agent can propose, what a person must approve, how to read the audit log and what to do when the agent is unsure.
- **Most important habit:** read the original description, not only the agent's reason.
- **Watch for:** `not_an_agent_tool` in the audit log. It means that an agent tried something it wasn't given.
- **Next, before real use:** make the agent report conflicting facts, show the description next to the reason on the approval page, and test on new scenarios that someone else has labelled. The current held-out set is used up for this prompt.

## Links

- Code: [agent harness](https://github.com/rubenjohnmendoza-dev/gatekeeper-mcp/tree/main/agent)
- Every result and mistake: [eval results](https://github.com/rubenjohnmendoza-dev/gatekeeper-mcp/blob/main/agent/results/README.md)
- Threats: [threat model](https://github.com/rubenjohnmendoza-dev/gatekeeper-mcp/blob/main/docs/threat-model.md)
- Demo: [60-second script](../demos/project-3-agent-demo-script.md)
