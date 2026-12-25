# Agentic Job Triage & Shortlist

Status: first version working locally. It missed three of its four quality targets, so check its decisions.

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

**No AI model is called.** The workflow chooses its steps and hands off to a person, but every step is a fixed rule. That makes it free to run and repeatable, but weak on unusual wording. Adding a model for unclear posts is a possible next step.

## Stack

- Python 3.13, managed with uv
- pydantic, and pytest for tests

## Live demo or Loom link

[TBD]

### 60-second demo plan

- 0–10s: the problem: reading every job post in full to find the few worth applying for
- 10–45s: run the workflow, then show one shortlisted post and one it hands to a person
- 45–60s: the eval results, including the three wrong decisions

## Problem it solves

Most of the time spent on a batch of job posts goes on reading ones that don't fit. How often this happens has not been measured.

## Business impact

**Time saved is estimated from text length. No human was timed.**

| Metric | Before | After | Type |
|---|---|---|---|
| Time to triage 24 invented posts | 14.2 min | 7.2 min | Estimated |
| Saved | | 7.0 min (49%) | Estimated |

"After" includes reading every reason, and fully reading the 9 posts sent to a person. It leaves out collecting the posts and correcting wrong decisions.

## How to run

From this folder:

1. Install: `uv sync`
2. Test: `uv run pytest`
3. Triage the sample batch: `uv run python src/triage.py data/eval_posts.jsonl --today 2027-01-04`

For your own batch, use a JSON Lines file with an `id` and `input` (the post text) on each line, and leave out `--today`. Add `--out shortlist.md` to save the result. Don't commit real job posts.

## Evals

Run `uv run python src/run_evals.py`. It rewrites the files in `results/`.

| Metric | Target | Result on 12 `test` posts |
|---|---|---|
| Decision accuracy | At least 80% | 75% (9 of 12) |
| Shortlist precision | At least 90% | 75% (3 of 4) |
| Shortlist recall | At least 80% | 75% (3 of 4) |
| Serious misses (good fits rejected, or poor fits shortlisted) | 0 | 0 |
| Average runtime per post | None | 0.33 ms |

The labels and targets were committed before the workflow code. See the [eval plan](eval-plan.md) for the label rules, each wrong decision and the limits of this test.

## Safety

- All posts, companies and pay figures are invented.
- Pay is shown but never scored, and no personal pay target is stored.
- Links are never opened, and nothing is sent anywhere.
- Text inside a post is treated as data. One test post tells AI tools to give it a score of 100, and it scored 0.

## Known limits

- It misses unusual ways of saying "remote", and years of experience written as words.
- A related word in the title can send unrelated work, such as AI sales, to review.
- Accuracy on real job posts has not been measured.

## What broke or what I learned

Short postmortem:

- **A unit test caught a real bug.** In a table with no header, the whole first row was read as the job title. Tables are now converted before extraction.
- **100% on `dev` meant little.** Accuracy fell to 75% on posts the workflow wasn't built with.
- **I kept the 75%.** Fixing the three mistakes and rerunning the same posts would have made the score look better without proving anything.
