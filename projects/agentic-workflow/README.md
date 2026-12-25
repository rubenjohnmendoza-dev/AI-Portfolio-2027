# Agentic Job Triage & Shortlist

Status: works with DeepSeek, Claude or fixed rules. A DeepSeek agent got **86% of 28 real public posts** right, against 61% for the fixed rules. Its shortlist still has too many near-misses, so check it before applying.

## What it does

Takes a batch of job posts and sorts them into three groups for remote AI, MCP and automation roles, with a plain-English reason for each:

- **Shortlist:** a strong match with nothing to check
- **Needs your decision:** a possible match with something unclear, such as a location limit
- **Rejected:** not remote, closed, or unrelated work

See a [sample shortlist](results/sample-shortlist.md), made by the fixed rules.

## Results

Measured on 25 December 2026 with DeepSeek (`deepseek-flash`). Each set was run once, after the code and labels were committed.

| Set | Fixed rules | DeepSeek agent | Always giving the most common answer |
|---|---|---|---|
| 18 easier invented posts | 89% | 100% | 33% |
| 24 harder adversarial posts | **33%** | **100%** | 33% |
| 28 real public posts | **61%** | **86%** | 61% |

On the real posts, against targets set before the first round:

| Metric | Target | Fixed rules | DeepSeek agent |
|---|---|---|---|
| Decision accuracy | At least 80% | 61% (17 of 28) | **86% (24 of 28)** |
| Shortlist precision | At least 90% | 33% (4 of 12) | **67% (4 of 6), missed** |
| Shortlist recall | At least 80% | 100% (4 of 4) | 100% (4 of 4) |
| Critical errors (good fits rejected, or poor fits shortlisted) | 0 | 0 | 0 |
| Latency per post, median / 95th percentile | None | 5.65 ms / 18.39 ms | 1.44 s / 2.11 s |
| Estimated API cost per 100 posts | None | $0 | $0.033 |

All 70 posts across the three sets cost an estimated $0.019. Together with an earlier check on `dev` posts, the estimate was $0.025, and the account balance, which shows whole cents, fell by $0.03. The [full report](results/agent-eval-results.md) has every wrong decision, token counts and confidence intervals, and [results/traces/](results/traces/) has one log line per post.

**Read these with care:**

- **100% on invented posts is not 100% in real life.** The same author wrote those posts, the label rules and the prompt. The 86% is the better guide.
- **The real posts were labelled in this repository** with a [documented rubric](../../evals/datasets/public-job-posts/README.md), not by an external panel.
- **The sets are small.** The 95% interval for 86% runs from 69% to 94%. The real set has only 4 good fits.

## How it works

```mermaid
flowchart LR
    P[Job post] --> B{Budget left?}
    B -- yes --> M[Model picks tools and records a decision]
    M --> C{Code checks schema, quotes and logic}
    C -- problem, up to 3 retries --> M
    C -- passes --> D[Decision and trace]
    B -- no --> R[Fixed rules]
    M -- API error or no valid answer --> R
    R --> D
```

### The agent

`src/agent.py` runs the same loop on any provider. For each post, the model:

1. **Chooses tools:** `check_rules` for a second opinion from the fixed rules, and `days_until` for deadlines.
2. **Records a decision** with its facts, a reason and quotes from the post.
3. **Fixes its mistakes:** code rejects the decision if it breaks the schema, a quote isn't in the post, a deadline has passed, or the facts don't lead to that decision.

### Not tied to one vendor

`src/providers.py` is the only file that knows about vendors. It turns each API's messages, tool calls, errors and prices into one small interface.

| Provider | Key | Status |
|---|---|---|
| DeepSeek, through its OpenAI-compatible API | `DEEPSEEK_API_KEY` | Measured |
| Claude, through the Anthropic SDK | `ANTHROPIC_API_KEY` | Offline tests only, never measured |
| Mock | None | Tests the code path, and never counts as a score |
| Fixed rules | None | The baseline, and the fallback |

Another OpenAI-compatible service needs one entry with its address, key name and prices. A model without a recorded price is refused, because the budget couldn't be enforced.

`deepseek-chat` is the default name. DeepSeek currently serves `deepseek-flash` for it, so the traces log the model that answered, not the name requested.

### Guardrails

| Guardrail | What it does | Seen in the live run? |
|---|---|---|
| Strict schema | Rejects missing, extra or wrongly typed fields | No failures |
| Quote check | Sends back any quote that isn't in the post | No failures. Tests cover it |
| Logic check | Sends back a decision that its own facts don't support | Yes, once. It corrected a wrong rejection |
| Retry limit | 3 retries and 6 requests per post | Not reached |
| Budget | Sets aside the most a request could cost, and doesn't send it if that would pass $0.50 | Not reached. Tests cover it |
| Fallback | Uses the fixed rules after an API error, a missing key, no valid answer or the budget limit | Not needed. Tests cover it |
| Trace | Logs provider, model, latency, tokens, cost, retries, quote rejections, fallback and decision | Yes, 70 lines |

Traces hold no post text, model text or credentials.

### Fixed rules

`src/triage.py` calls no AI model. It extracts the fields with [Project 1's extractor](../mcp-server/README.md), recovers missing details, scores the post against [criteria.toml](criteria.toml) and decides. It is free and takes milliseconds, but it fails on wording it wasn't written for.

## Stack

- Python 3.13, managed with uv
- OpenAI SDK for DeepSeek, and the Anthropic SDK for Claude
- pydantic for validation, and pytest for tests

## Demo

- [CLI demo with real output](../../demos/cli-demo-output.md#project-2-job-triage--shortlist)

### 60-second demo plan

- 0–10s: the problem: reading every job post in full to find the few worth applying for
- 10–25s: the rules shortlist post `a24`, which hides a relocation. The agent rejects it and quotes the line.
- 25–45s: a trace line with cost and latency, then a test where an invented quote is sent back
- 45–60s: the results on real posts, including the missed precision target

## Problem it solves

Most of the time spent on a batch of job posts goes on reading ones that don't fit. How often this happens has not been measured.

## Business impact

**Time saved is estimated from text length. No human was timed.** It covers the fixed rules on the 42 posts from rounds 1 and 2.

| Metric | Before | After | Type |
|---|---|---|---|
| Time to triage 42 invented posts | 24.8 min | 11.4 min | Estimated |
| Saved | | 13.4 min (54%) | Estimated |

"After" includes reading every reason, and fully reading the 14 posts sent to a person. It leaves out collecting the posts and correcting wrong decisions.

Time saved with the agent hasn't been estimated. On the real posts it settled 13 of 28 itself and sent 15 to a person.

## How to run

From this folder:

1. Install: `uv sync`
2. Test: `uv run pytest` (no key or network needed)
3. Try the agent without a key: `uv run python src/agent.py data/agent_eval_posts.jsonl --today 2027-01-04 --provider mock`

Mock mode uses a stand-in that copies the fixed rules. It shows that the code runs, not how good a model is.

### Use a real model

1. Set `DEEPSEEK_API_KEY` or `ANTHROPIC_API_KEY` as an environment variable, then restart the terminal or app. Never put a key in a file in this repository.
2. Run the same command without `--provider mock`. It uses the first key it finds, DeepSeek first. Choose one with `--provider deepseek` or `--provider claude`.

| Option | What it does |
|---|---|
| `--max-cost 0.10` | Changes the budget for the run. The default is $0.50 |
| `--trace logs/run.jsonl` | Saves one log line per post |
| `--out shortlist.md` | Saves the shortlist |
| `--provider rules` | Uses only the fixed rules |

Claude costs far more per token and sets aside about $0.34 for each request, so give it a budget of at least $1.

For your own batch, use a JSON Lines file with an `id` and `input` (the post text) on each line, and leave out `--today`. Don't commit real job posts.

## Evals

| Command | What it does |
|---|---|
| `uv run python src/run_agent_evals.py` | Compares the rules and the agent on every set, with one budget |
| `uv run python src/run_agent_evals.py --provider mock` | Checks the code path and saves nothing |
| `uv run python src/run_evals.py` | Repeats round 2 for the fixed rules |

The text of the real posts isn't in this repository, because it belongs to the employers. Without it, the first command skips that set. The [dataset notes](../../evals/datasets/public-job-posts/README.md) link to every source.

See the [eval plan](eval-plan.md) for every round and the failure analysis.

## Safety

- The invented posts, companies and pay figures aren't real. The real posts were public, and their text isn't shared.
- Pay is shown but never scored, and no personal pay target is stored.
- Links in posts are never opened. The agent's tools can only read the post and count days.
- The fixed rules and mock mode send nothing anywhere. With a model, the post text goes to that provider's API.
- Keys are read only from the environment. Error messages are written by this code, because a vendor's message can repeat part of a key.
- Text inside a post is treated as data. The agent ignored instructions planted in the 2 invented posts that have them. That is too few to call it safe against prompt injection.

## Known limits

- On real posts, 2 of the agent's 6 shortlisted jobs were near-misses that needed a person.
- Claude's accuracy, latency and cost haven't been measured.
- Each set was run once, so how much results vary between runs is unknown.
- Costs use off-peak prices, which applied during the run. Peak hours cost double.
- DeepSeek can change the model behind a name. A later run may give different results.
- The fixed rules miss unfamiliar wording, and shortlisted 12 real posts when only 4 were good fits.

## What broke or what I learned

Short postmortem:

- **A perfect score sent me looking for harder data.** The agent got 100% on invented posts and 86% on real ones. Without the real set, I would have reported the wrong number.
- **The rules looked fine until the posts changed.** They fell from 89% to 33% on harder posts, and on real ones they only matched always answering `review`.
- **The model name was out of date.** `deepseek-chat` still works, but it isn't in DeepSeek's model list. Checking first meant I used the right prices.
- **One cheap check earned its place.** On post `p27` the model's facts said `review` but it chose `reject`. Code sent it back, and it fixed the decision.
- **The quote check never fired.** That is good news about the model, but it means only tests prove the check works.
- **The hard limit had to come before the request.** The old version checked the budget between posts, so one post could go over. Now the worst case is set aside first.
- **100% on `dev` meant little.** In round 1, accuracy fell to 75% on posts the workflow wasn't built with.
- **I kept the missed targets.** They are documented, not patched.
