# Eval plan

## Question

Does the workflow sort invented job posts into shortlist, review and reject the way the written label rules say it should?

## Dataset

- File: `data/eval_posts.jsonl`, one JSON object per line, with `id`, `split`, `input`, `expected` and `tags`
- 24 invented posts: 12 `dev` and 12 `test`, each with 4 good, 4 borderline and 4 poor fits
- Evals run as if today is 4 January 2027, so deadlines always give the same answer.

`dev` posts can be used to improve the workflow. `test` posts are run only after the code is finished, and the code isn't changed to fit them.

## Label rules

| Label | Expected decision | Rule |
|---|---|---|
| Good fit | `shortlist` | Fully remote with no location limit, the main work is building AI, automation or MCP systems, asks for 5 years or less, and is still open |
| Borderline | `review` | The work fits at least partly, but a person must decide. Examples: remote status not stated, limited to some countries, more than 5 years asked for, or a related role that isn't mainly building |
| Poor fit | `reject` | Not fully remote, closed, or the main work is unrelated |

## Metrics and pass thresholds

These were set before the first run.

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

Run on 25 December 2026, once, after the code was finished. Full output: [results/eval-results.md](results/eval-results.md).

| Metric | Threshold | `test` result | Met? |
|---|---|---|---|
| Decision accuracy | At least 80% | 75% (9 of 12) | No |
| Shortlist precision | At least 90% | 75% (3 of 4) | No |
| Shortlist recall | At least 80% | 75% (3 of 4) | No |
| Serious misses | 0 | 0 | Yes |
| Runtime for each post | None | 0.33 ms on average | Not applicable |

`dev` scored 100%, but the workflow was built with those posts, so that isn't evidence of quality.

### Wrong decisions

| Post | What happened | Cause |
|---|---|---|
| `t02` | A good fit went to review | "Nobody has an office, so live wherever you like" isn't a remote phrase it knows |
| `t08` | A borderline job was shortlisted | It reads "10 years" but not "ten years" |
| `t11` | An AI sales job went to review | "AI" in the title plus remote work scores exactly 45, the review cut-off |

### Limits

- With 12 test posts, one decision changes accuracy by about 8 points.
- The same author (Claude Code, directed by me) wrote the posts, labels and workflow, so `test` was unseen by the code but not independent.
- The workflow hasn't been run on real job posts.

### Next round

Fix the three causes, then write new test posts. These 12 are no longer unseen, so they should move to `dev`.
