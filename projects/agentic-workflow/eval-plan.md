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
