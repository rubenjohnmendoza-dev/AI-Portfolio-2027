# Loom recording guide

Two recordings of about 60 seconds each. Everything on screen is invented data.

## Set up once

1. Turn on Do Not Disturb. Close other tabs and apps.
2. Open PowerShell in the repository root and paste this. It hides your username and clears the screen:

   ```powershell
   function prompt { "> " }; Clear-Host
   ```

3. Make the text large enough to read on a phone.
4. In Loom, record **one window**, not the full screen. Folder paths and window titles can show your Windows username.
5. Do one practice run. Small mistakes are fine.

## Video 1: Job Post Tracker

Follow the [Project 1 demo script](project-1-demo-script.md). It has the sample post, what to click and what to say.

## Video 2: Job Triage & Shortlist

Before you record, open these in preview mode:

- [sample-shortlist.md](../projects/agentic-workflow/results/sample-shortlist.md)
- [eval-results.md](../projects/agentic-workflow/results/eval-results.md)

| Time | Show | Say |
|---|---|---|
| 0–10s | The top of the sample shortlist | "Most of the time spent on job posts goes on reading ones that don't fit. This workflow sorts them for me." |
| 10–20s | Paste the command below and press Enter | "It reads 42 invented posts and scores each one against written criteria. It uses fixed rules, not an AI model." |
| 20–40s | The sample shortlist: one job under Shortlist, then one under Needs your decision | "Every decision has a reason. When something is unclear, like a location limit, it hands the job to me." |
| 40–55s | The Summary table in the eval results, `test` column | "On 18 posts it hadn't seen, it got 89% of decisions right. It missed my 90% target for shortlist precision, at 86%." |
| 55–60s | The wrong decisions under `test` | "I documented the two mistakes instead of tuning the rules to pass the test." |

Command:

```powershell
uv run --frozen --directory projects/agentic-workflow python src/triage.py data/eval_posts.jsonl --today 2027-01-04
```

## Numbers to get right

| | Project 1 | Project 2 |
|---|---|---|
| Quality | 80.8% of fields right on 20 posts | 89% of decisions right on 18 new posts |
| Weak spot | Tables and chatty posts | Shortlist precision, 86% against a 90% target |
| Time saved | Estimated 53% | Estimated 54% |

If you mention time saved, say "estimated". It is modeled from text length, not timed.

Don't run the benchmark or eval scripts just before recording. They overwrite the results files, and the runtimes change slightly.

## After recording

1. Watch each video once. Check for names, paths, emails and notifications.
2. Send Claude the two Loom links to replace the placeholders.
