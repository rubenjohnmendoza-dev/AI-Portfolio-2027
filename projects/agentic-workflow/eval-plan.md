# Eval plan

## Question

Does the workflow sort invented job posts into shortlist, review and reject the way the written label rules say it should?

## Dataset

- File: `data/eval_posts.jsonl`, one JSON object per line, with `id`, `split`, `input`, `expected` and `tags`
- 42 invented posts, split evenly between good, borderline and poor fits: 24 `dev` and 18 `test`
- Round 1 used 12 `dev` and 12 `test` posts. Its `test` posts then moved to `dev`, and round 2 added 18 new `test` posts.
- Evals run as if today is 4 January 2027, so deadlines always give the same answer.

`dev` posts can be used to improve the workflow. `test` posts are run only after the code is finished, and the code isn't changed to fit them.

## Label rules

| Label | Expected decision | Rule |
|---|---|---|
| Good fit | `shortlist` | Fully remote with no location limit, the main work is building AI, automation or MCP systems, asks for 5 years or less, and is still open |
| Borderline | `review` | The work fits at least partly, but a person must decide. Examples: remote status not stated, limited to some countries, more than 5 years asked for, or a related role that isn't mainly building |
| Poor fit | `reject` | Not fully remote, closed, or the main work is unrelated |

## Metrics and pass thresholds

These were set before the first run and haven't changed.

| Metric | Meaning | Pass threshold on `test` |
|---|---|---|
| Decision accuracy | Decisions that match the label | At least 80% |
| Shortlist precision | Shortlisted jobs that are good fits | At least 90% |
| Shortlist recall | Good fits that were shortlisted | At least 80% |
| Serious misses | Good fits rejected, or poor fits shortlisted | 0 |
| Runtime | Measured time for each post | No threshold |

Time saved is always an estimate from text length. No human is timed.

## Process

1. Write the posts, labels, criteria and thresholds. Commit them before the workflow code.
2. Build and improve the workflow using `dev` only.
3. Run `test` and report the result, including every wrong decision.

## Results

Both rounds ran on 25 December 2026. Each `test` set was run once, after the code was finished.

| Metric | Threshold | Round 1 (12 posts) | Round 2 (18 new posts) | Round 2 met it? |
|---|---|---|---|---|
| Decision accuracy | At least 80% | 75% (9 of 12) | 89% (16 of 18) | Yes |
| Shortlist precision | At least 90% | 75% (3 of 4) | 86% (6 of 7) | **No** |
| Shortlist recall | At least 80% | 75% (3 of 4) | 100% (6 of 6) | Yes |
| Serious misses | 0 | 0 | 0 | Yes |
| Average runtime per post | None | 0.33 ms | 0.34 ms | Not applicable |

The rounds used different posts, so part of the change could come from the posts and not the rules.

## Round 2

Full output: [results/eval-results.md](results/eval-results.md).

### What changed in the rules

- **Remote wording:** it now recognizes free choice of place, having no office, spread-out teams, and locations such as "Anywhere". Being remote only some days a week counts as not remote.
- **Experience:** it reads numbers written as words, and counts years only when they are about experience. A company's age no longer matters.
- **Unrelated titles:** titles about other work, such as sales, marketing or hiring, get no title points. The list is in [criteria.toml](criteria.toml).

### Wrong decisions

| Post | What happened | Cause |
|---|---|---|
| `v12` | A technical writing job was shortlisted instead of sent to review | The title was "Technical Writer, AI Developer Tools", and "Developer" counted as a building word |
| `v15` | An on-site job went to review instead of being rejected | "You will be at our factory every working day" isn't an on-site phrase it knows |

### Why the code wasn't patched

Precision missed its threshold because of one post, `v12`. Fixing it and rerunning these 18 posts would raise the score without showing that the workflow works on new posts. Both causes are left for round 3, which needs another new test set.

## Round 1

| Metric | Threshold | Result | Met? |
|---|---|---|---|
| Decision accuracy | At least 80% | 75% (9 of 12) | No |
| Shortlist precision | At least 90% | 75% (3 of 4) | No |
| Shortlist recall | At least 80% | 75% (3 of 4) | No |
| Serious misses | 0 | 0 | Yes |
| Runtime for each post | None | 0.33 ms on average | Not applicable |

`dev` scored 100% in both rounds, but the workflow was built with those posts, so that isn't evidence of quality.

### Wrong decisions

| Post | What happened | Cause |
|---|---|---|
| `t02` | A good fit went to review | "Nobody has an office, so live wherever you like" isn't a remote phrase it knows |
| `t08` | A borderline job was shortlisted | It reads "10 years" but not "ten years" |
| `t11` | An AI sales job went to review | "AI" in the title plus remote work scores exactly 45, the review cut-off |

## Limits

- The test sets are small. In round 2, one decision changes accuracy by about 6 points, and one wrong shortlist changes precision by about 14.
- The same author (Claude Code, directed by me) wrote the posts, labels and workflow. The posts were new to the code, but not independent.
- The workflow hasn't been run on real job posts.
- Time saved is modeled from text length, not timed with a stopwatch.

## Version 2: what a true agentic layer would need

This was the plan before the Claude agent was built:

1. **A model for unclear posts only.** Clear posts stay with the rules, so cost stays low.
2. **Tools the model can choose between,** such as extracting fields, checking a rule or asking a person.
3. **Structured output** with a decision and a quote from the post as evidence, checked by code.
4. **Limits:** a maximum number of steps, a cost cap, and no access to links, files or messages. Post text stays untrusted.
5. **Logs** of each step, model, prompt version, cost and latency.
6. **A fair comparison** with these rules on a new test set, ideally with posts and labels from someone else. The model stays only if it beats the rules.

## Round 3: rules against the Claude agent

Written before any agent code.

- **Posts:** `data/agent_eval_posts.jsonl`, 24 new invented posts: 8 good, 8 borderline and 8 poor fits. The label rules and thresholds above still apply.
- **More label detail:** a time zone limit, unclear travel or conflicting remote details are borderline. Remote work that later requires relocation is a poor fit.
- **Comparison:** the fixed rules and the agent run on the same posts. The rules aren't changed for this round.
- **Deliberately hard:** many posts use wording the rules weren't written for, so the rules may score lower here than in round 2.
- **Reported:** accuracy, precision, recall, serious misses, latency, cost, and how often the agent fell back to the rules. A fallback is counted separately and is never credited to the agent.
- **Mock runs don't count.** They test the code path only and never produce a score for Claude.
- **Decision rule:** the agent replaces the rules as the recommended mode only if it beats them on accuracy with 0 serious misses.

### Round 3 results so far

Run on 25 December 2026. Full output: [results/agent-eval-results.md](results/agent-eval-results.md).

| Metric | Target | Fixed rules | Claude agent |
|---|---|---|---|
| Decision accuracy | At least 80% | 33% (8 of 24) | Not measured |
| Shortlist precision | At least 90% | 29% (2 of 7) | Not measured |
| Shortlist recall | At least 80% | 25% (2 of 8) | Not measured |
| Serious misses | 0 | 5 | Not measured |

- **The rules missed every target.** They weren't changed for this round, and they won't be tuned to these posts.
- **The agent hasn't been run against Claude,** because no API key was available. Its code is covered by offline tests only.
- **No recommendation yet.** The decision rule above needs a real agent run.

How the agent compares with the version 2 plan:

| Planned | Built |
|---|---|
| A model for unclear posts only | Changed: Claude reads every post, because the rules are often wrong when they look certain |
| Tools the model can choose between | Yes: three tools |
| Structured output with evidence, checked by code | Yes |
| Limits on steps, cost and access | Yes: 6 requests per post, a cost limit per batch, and tools that can't change or send anything |
| Logs of each step, model, prompt version, cost and latency | Partly: tools used, latency and estimated cost. Prompt versions are tracked only in Git |
| A fair comparison on new posts | Ready, waiting for a key. The posts were still written by the same author |
