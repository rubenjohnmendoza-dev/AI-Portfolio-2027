# Eval plan

## Question

Does the workflow sort job posts into shortlist, review and reject the way the written label rules say it should?

## Dataset

Rounds 1 and 2 use this set. Rounds 3 and 4 describe theirs below.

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
| Critical errors, called serious misses in rounds 1 and 2 | Good fits rejected, or poor fits shortlisted | 0 |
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
- Rounds 1 to 3 used no real job posts. Round 4 adds 28.
- Time saved is modeled from text length, not timed with a stopwatch.

## Version 2: what a true agentic layer would need

This was the plan before the Claude agent was built:

1. **A model for unclear posts only.** Clear posts stay with the rules, so cost stays low.
2. **Tools the model can choose between,** such as extracting fields, checking a rule or asking a person.
3. **Structured output** with a decision and a quote from the post as evidence, checked by code.
4. **Limits:** a maximum number of steps, a cost cap, and no access to links, files or messages. Post text stays untrusted.
5. **Logs** of each step, model, prompt version, cost and latency.
6. **A fair comparison** with these rules on a new test set, ideally with posts and labels from someone else. The model stays only if it beats the rules.

## Round 3: rules against the agent

Written before any agent code.

- **Posts:** `data/agent_eval_posts.jsonl`, 24 new invented posts: 8 good, 8 borderline and 8 poor fits. The label rules and thresholds above still apply.
- **More label detail:** a time zone limit, unclear travel or conflicting remote details are borderline. Remote work that later requires relocation is a poor fit.
- **Comparison:** the fixed rules and the agent run on the same posts. The rules aren't changed for this round.
- **Deliberately hard:** many posts use wording the rules weren't written for, so the rules may score lower here than in round 2.
- **Reported:** accuracy, precision, recall, serious misses, latency, cost, and how often the agent fell back to the rules. A fallback is counted separately and is never credited to the agent.
- **Mock runs don't count.** They test the code path only and never produce a score.
- **Decision rule:** the agent replaces the rules as the recommended mode only if it beats them on accuracy with 0 serious misses.

### Round 3 results

The rules ran on 25 December 2026, before any model was available. The agent ran later the same day, as part of round 4. The rules and the prompt weren't changed in between.

| Metric | Target | Fixed rules | DeepSeek agent |
|---|---|---|---|
| Decision accuracy | At least 80% | 33% (8 of 24) | 100% (24 of 24) |
| Shortlist precision | At least 90% | 29% (2 of 7) | 100% (8 of 8) |
| Shortlist recall | At least 80% | 25% (2 of 8) | 100% (8 of 8) |
| Critical errors | 0 | 5 | 0 |

By the decision rule above, the agent replaces the rules as the recommended mode.

How the agent compares with the version 2 plan:

| Planned | Built |
|---|---|
| A model for unclear posts only | Changed: the model reads every post, because the rules are often wrong when they look certain |
| Tools the model can choose between | Yes: three tools |
| Structured output with evidence, checked by code | Yes |
| Limits on steps, cost and access | Yes: 6 requests and 3 retries per post, a hard budget per run, and tools that can't change or send anything |
| Logs of each step, model, prompt version, cost and latency | Mostly: everything except prompt versions, which are tracked only in Git |
| A fair comparison on new posts | Partly: round 4 adds real posts, but the labels still come from this repository |

## Round 4: a real model and real posts

### What was fixed before the run

- **Labels first.** The 28 real posts were frozen and labelled in commit `8740892`, before the DeepSeek code was committed in `12fe356`.
- **No tuning.** The prompt is the one from round 3, unchanged. Only `dev` posts were used to test the DeepSeek connection.
- **One run.** Every set was run once, on 25 December 2026, with temperature 0 and a $0.50 budget.
- **Same rules.** The label rules and targets haven't changed since round 1. Real posts needed more detail, which is in the [dataset notes](../../evals/datasets/public-job-posts/README.md#label-rubric).

### Results

Full output: [results/agent-eval-results.md](results/agent-eval-results.md).

| Metric | Target | Rules, 18 easier | Agent, 18 easier | Rules, 24 harder | Agent, 24 harder | Rules, 28 real | Agent, 28 real |
|---|---|---|---|---|---|---|---|
| Decision accuracy | At least 80% | 89% | 100% | 33% | 100% | 61% | **86%** |
| Shortlist precision | At least 90% | 86% | 100% | 29% | 100% | 33% | **67%, missed** |
| Shortlist recall | At least 80% | 100% | 100% | 25% | 100% | 100% | 100% |
| Good fits rejected | 0 | 0 | 0 | 3 | 0 | 0 | 0 |
| Poor fits shortlisted | 0 | 0 | 0 | 2 | 0 | 0 | 0 |

| Agent only | 18 easier | 24 harder | 28 real |
|---|---|---|---|
| Latency per post, median / 95th percentile | 1.46 s / 1.98 s | 1.47 s / 1.92 s | 1.44 s / 2.11 s |
| Input / output tokens | 41,080 / 4,764 | 55,117 / 6,719 | 110,002 / 7,158 |
| Estimated cost per post | $0.00022 | $0.00023 | $0.00033 |
| Estimated cost per 100 posts | $0.022 | $0.023 | $0.033 |
| Decisions sent back for a bad quote | 0 of 18 | 0 of 24 | 0 of 29 |
| Retries per post, average | 0 | 0 | 0.04 |
| Posts that fell back to the rules | 0 | 0 | 0 |

- **The rules did no better on real posts than always answering `review`,** which also scores 61%.
- **The agent beat that by 25 points.** The 95% interval, 69% to 94%, is wide because the set is small.
- **Without the 6 posts marked as judgement calls,** the agent scored 91% (20 of 22) and the rules 64% (14 of 22).

### Failure taxonomy

The agent's 4 wrong decisions were all on real posts, and all about the same question: is this *mainly building* AI, or work next to it? It made no mistakes about location limits, years or closed posts, but it missed unclear travel in `p06`.

| Type | Post | Label | Agent | What happened |
|---|---|---|---|---|
| Mixed duties read as building | `p06` | review | shortlist | It saw the AI engineering work, but not the advisory half or the site visits with unclear travel |
| Product work read as AI building | `p09` | review | shortlist | A full-stack job with some scoring and ranking logic. A judgement call |
| Related work read as unrelated | `p02` | review | reject | A data-ingestion job with a forward-deployed title. A judgement call |
| Unrelated work read as related | `p07` | reject | review | Labelling road images for an AI project. It noticed the work wasn't building, but didn't call it unrelated |

The fixed rules failed in more ways, and more seriously:

| Type | Examples | What happened |
|---|---|---|
| Missed location limit | `p13`, `p15`, `p16`, `p18`, `a10`, `a13` | Country and time zone limits in unfamiliar wording were shortlisted |
| Title taken as the job | `p02`, `p06`, `p09`, `p12`, `v12`, `a21` | A target title counted more than the duties |
| Wrong number of years | `p17`, `a05` | On `p17`, 10 days of vacation was read as 10 years of experience |
| Unfamiliar remote wording | `a02`, `a04`, `a06`, `a17`, `a18` | Remote and on-site phrases it wasn't written for |
| Missed closing or relocation | `a20`, `a24` | A closed job and one with required relocation were shortlisted |

### What the guardrails did

- **The logic check fixed one real post.** On `p27` the model listed facts that lead to `review`, then chose `reject`. Code sent it back, and the second answer was right.
- **The quote check, budget and fallbacks weren't triggered.** Offline tests are the only evidence that they work.

### Not measured

- **Claude:** no Anthropic key was used, so nothing here says how it compares.
- **Variation between runs:** each set was run once.
- **Agreement between labellers:** there was only one.
- **Time saved with the agent:** the 54% estimate covers the fixed rules on earlier posts.

### Next

1. Define "mainly building" more sharply, using new posts. These 28 can't be used to tune and then to prove it.
2. Have someone else label a sample, and report how often they agree.
3. Run each set several times to measure variation.
