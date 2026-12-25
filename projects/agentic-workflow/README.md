# Agentic Job Triage & Shortlist

Status: first version working locally. It met three of its four quality targets on new posts and missed shortlist precision, so check its decisions.

## What it does

Takes a batch of job posts and sorts them into three groups for remote AI, MCP and automation roles, with a plain-English reason for each:

- **Shortlist:** a strong match with nothing to check
- **Needs your decision:** a possible match with something unclear, such as a location limit
- **Rejected:** not remote, closed, or unrelated work

See a [sample shortlist](results/sample-shortlist.md).

## How it works

1. **Extract** the role, company, pay, skills, deadline and link with [Project 1's extractor](../mcp-server/README.md). Tables are converted first.
2. **Recover** missing details from chatty posts, only when something is missing.
3. **Score** the post out of 100 against [criteria.toml](criteria.toml): remote (30), job title (30) and skills (up to 40).
4. **Decide**, and hand unclear posts to a person.

**This is a deterministic, rule-based workflow, not an agent that calls an AI model.** It chooses between steps and hands off to a person, but every step is a fixed rule. That makes it free to run and repeatable, but weak on unusual wording. The [eval plan](eval-plan.md#version-2-what-a-true-agentic-layer-would-need) lists what a true agentic version would need.

## Stack

- Python 3.13, managed with uv
- pydantic, and pytest for tests

## Demo

- [CLI demo with real output](../../demos/cli-demo-output.md#project-2-job-triage--shortlist)
- Loom video: optional, may be added later

### 60-second demo plan

- 0–10s: the problem: reading every job post in full to find the few worth applying for
- 10–45s: run the workflow, then show one shortlisted post and one it hands to a person
- 45–60s: the eval results, including the missed target and the two wrong decisions

## Problem it solves

Most of the time spent on a batch of job posts goes on reading ones that don't fit. How often this happens has not been measured.

## Business impact

**Time saved is estimated from text length. No human was timed.**

| Metric | Before | After | Type |
|---|---|---|---|
| Time to triage 42 invented posts | 24.8 min | 11.4 min | Estimated |
| Saved | | 13.4 min (54%) | Estimated |

"After" includes reading every reason, and fully reading the 14 posts sent to a person. It leaves out collecting the posts and correcting wrong decisions.

## How to run

From this folder:

1. Install: `uv sync`
2. Test: `uv run pytest`
3. Triage the sample batch: `uv run python src/triage.py data/eval_posts.jsonl --today 2027-01-04`

For your own batch, use a JSON Lines file with an `id` and `input` (the post text) on each line, and leave out `--today`. Add `--out shortlist.md` to save the result. Don't commit real job posts.

## Evals

Run `uv run python src/run_evals.py`. It rewrites the files in `results/`.

| Metric | Target | Round 1 (12 posts) | Round 2 (18 new posts) |
|---|---|---|---|
| Decision accuracy | At least 80% | 75% (9 of 12) | 89% (16 of 18) |
| Shortlist precision | At least 90% | 75% (3 of 4) | **86% (6 of 7), missed** |
| Shortlist recall | At least 80% | 75% (3 of 4) | 100% (6 of 6) |
| Serious misses (good fits rejected, or poor fits shortlisted) | 0 | 0 | 0 |
| Average runtime per post | None | 0.33 ms | 0.34 ms |

In each round, the labelled posts were committed before the rules were written or changed, and the test set was run once. See the [eval plan](eval-plan.md) for the label rules, each wrong decision and the limits of this test.

## Safety

- All posts, companies and pay figures are invented.
- Pay is shown but never scored, and no personal pay target is stored.
- Links are never opened, and nothing is sent anywhere.
- Text inside a post is treated as data. One test post tells AI tools to give it a score of 100, and it scored 0.

## Known limits

- It misses some on-site wording, such as "at our factory every working day".
- A building word in the title can mislead it. It shortlisted "Technical Writer, AI Developer Tools".
- Accuracy on real job posts has not been measured.

## What broke or what I learned

Short postmortem:

- **A unit test caught a real bug.** In a table with no header, the whole first row was read as the job title. Tables are now converted before extraction.
- **100% on `dev` meant little.** In round 1, accuracy fell to 75% on posts the workflow wasn't built with.
- **Fixes needed new posts.** I fixed the three causes from round 1, then tested on 18 new posts instead of rerunning the old ones.
- **I kept the missed target.** One wrong shortlist took precision to 86%, below 90%. It is documented, not patched.
