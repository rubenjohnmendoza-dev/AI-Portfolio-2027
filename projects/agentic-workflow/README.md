# Agentic Job Triage & Shortlist

Status: the fixed rules work, but only on familiar wording. A Claude agent is built and tested offline, but **its accuracy hasn't been measured yet**. Check every decision.

## What it does

Takes a batch of job posts and sorts them into three groups for remote AI, MCP and automation roles, with a plain-English reason for each:

- **Shortlist:** a strong match with nothing to check
- **Needs your decision:** a possible match with something unclear, such as a location limit
- **Rejected:** not remote, closed, or unrelated work

See a [sample shortlist](results/sample-shortlist.md).

## How it works

There are two ways to run it, and both use the same written label rules.

### Claude agent

`src/agent.py` calls the Claude API (`claude-opus-5-6`). For each post, Claude:

1. **Chooses tools:** `check_rules` for a second opinion from the fixed rules, and `days_until` for deadlines.
2. **Records a decision** with its facts, a reason and quotes from the post.
3. **Fixes its mistakes:** code rejects a decision if a quote isn't in the post, a deadline has passed, or the facts don't lead to that decision. Claude then tries again.

**The fixed rules are the fallback.** They take over if there is no API key, the API fails, Claude declines, it takes more than 6 requests, or the batch reaches its cost limit ($2 by default). Every fallback is reported.

### Fixed rules

`src/triage.py` calls no AI model. It extracts the fields with [Project 1's extractor](../mcp-server/README.md), recovers missing details, scores the post against [criteria.toml](criteria.toml) and decides. It is free and takes under a millisecond, but it fails on wording it wasn't written for.

## Stack

- Python 3.13, managed with uv
- Anthropic Python SDK: tool use, strict schemas and refusal fallbacks
- pydantic, and pytest for tests

## Demo

- [CLI demo with real output](../../demos/cli-demo-output.md#project-2-job-triage--shortlist)

### 60-second demo plan

- 0–10s: the problem: reading every job post in full to find the few worth applying for
- 10–45s: run the workflow, then show one shortlisted post and one it hands to a person
- 45–60s: the eval results, including the missed target and the two wrong decisions

## Problem it solves

Most of the time spent on a batch of job posts goes on reading ones that don't fit. How often this happens has not been measured.

## Business impact

**Time saved is estimated from text length. No human was timed.** It covers the fixed rules on the 42 posts from rounds 1 and 2. On harder posts they make many more mistakes, so the real saving would be smaller.

| Metric | Before | After | Type |
|---|---|---|---|
| Time to triage 42 invented posts | 24.8 min | 11.4 min | Estimated |
| Saved | | 13.4 min (54%) | Estimated |

"After" includes reading every reason, and fully reading the 14 posts sent to a person. It leaves out collecting the posts and correcting wrong decisions.

## How to run

From this folder:

1. Install: `uv sync`
2. Test: `uv run pytest` (no key or network needed)
3. Try the agent without a key: `uv run python src/agent.py data/agent_eval_posts.jsonl --today 2027-01-04 --mock`

Mock mode uses a stand-in for Claude that copies the fixed rules. It shows that the code runs, not how good Claude is.

### Use Claude

1. Create an API key at https://platform.claude.com. API use is billed separately from a Claude subscription.
2. Set it as the `ANTHROPIC_API_KEY` environment variable. Never put it in a file in this repository. An `ant auth login` sign-in ([ant CLI](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart)) also works.
3. Run the same command without `--mock`. Change the cost limit with `--max-cost 0.50`. The limit is checked between posts, so one post can go slightly over.

Use `--rules` to run only the fixed rules. For your own batch, use a JSON Lines file with an `id` and `input` (the post text) on each line, and leave out `--today`. Add `--out shortlist.md` to save the result. Don't commit real job posts.

## Evals

| Command | What it does |
|---|---|
| `uv run python src/run_agent_evals.py` | Compares the rules and Claude on 24 unseen posts |
| `uv run python src/run_agent_evals.py --mock` | Checks the code path and saves nothing |
| `uv run python src/run_evals.py` | Repeats round 2 for the fixed rules |

| Metric | Target | Rules, round 2 (18 posts) | Rules, round 3 (24 harder posts) | Claude agent, round 3 |
|---|---|---|---|---|
| Decision accuracy | At least 80% | 89% (16 of 18) | **33% (8 of 24)** | Not measured |
| Shortlist precision | At least 90% | 86% (6 of 7), missed | **29% (2 of 7)** | Not measured |
| Shortlist recall | At least 80% | 100% (6 of 6) | **25% (2 of 8)** | Not measured |
| Serious misses (good fits rejected, or poor fits shortlisted) | 0 | 0 | **5** | Not measured |
| Latency per post | None | 0.34 ms average | 0.37 ms median | Not measured |

Always giving the same answer would also score 33% in round 3. The posts were written to be hard for keyword rules, so this shows where the rules stop working, not how they do on typical posts.

In every round, the labelled posts were committed before the code they test. See the [round 3 report](results/agent-eval-results.md), the [round 2 report](results/eval-results.md) and the [eval plan](eval-plan.md).

## Safety

- All posts, companies and pay figures are invented.
- Pay is shown but never scored, and no personal pay target is stored.
- Links in posts are never opened. The agent's tools can only read the post and count days.
- The fixed rules and mock mode send nothing anywhere. Claude mode sends the post text to the Claude API.
- No key is stored in the code, and an invalid key is reported without being shown.
- Text inside a post is treated as data. Two eval posts contain instructions aimed at AI tools. The fixed rules ignored both, and Claude hasn't been tested on them yet.

## Known limits

- The Claude agent's accuracy, latency and cost are unknown until it is run with a key.
- The fixed rules miss unfamiliar wording for remote work, location limits, closed posts and job titles.
- A building word in the title can mislead the rules. They shortlisted "Technical Writer, AI Developer Tools".
- Accuracy on real job posts has not been measured.

## What broke or what I learned

Short postmortem:

- **A unit test caught a real bug.** In a table with no header, the whole first row was read as the job title. Tables are now converted before extraction.
- **100% on `dev` meant little.** In round 1, accuracy fell to 75% on posts the workflow wasn't built with.
- **Fixes needed new posts.** I fixed the three causes from round 1, then tested on 18 new posts instead of rerunning the old ones.
- **I kept the missed target.** One wrong shortlist took precision to 86%, below 90%. It is documented, not patched.
- **A good score didn't mean the rules were general.** They fell from 89% to 33% on harder posts. That is the best case for testing a model.
- **The SDK has two different "no credentials" errors.** A test found the second one before it could crash a run.
