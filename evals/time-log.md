# Time log

Times for the same task done by hand (before) and with the tool (after).

## How to measure

1. Decide what counts as start and finish, and use the same rule every time.
2. Time at least 5 manual runs before building the tool.
3. Time at least 5 runs with the tool, on tasks of similar size. Include checking and fixing its output.
4. Log every run, including slow and failed ones.
5. Compare medians, not best times.

Use only personal, public or invented data. Don't log employer or client details here.

## Job post tracker: how these numbers were made

**The baseline is modeled, not timed. No human did these tasks with a stopwatch.** I chose an automated benchmark instead of steps 2 and 3 above.

- **Manual (modeled):** estimated from text length, as reading the post at 238 words per minute and typing the six fields at 40 words per minute.
- **Tool (measured):** the median of 20 real calls per post. It covers the tool only, not pasting, Claude's response time, checking or fixing.
- **Errors to fix:** fields that didn't match the known answer.

Full method and results for all 20 posts: [benchmark-results.md](benchmark-results.md). The first five posts are in [job-post-timing-set.md](job-post-timing-set.md).

## Runs

| Date | Project | Task | Method (manual / tool) | Time | Errors to fix | Notes |
|---|---|---|---|---|---|---|
| 2026-12-25 | Job post tracker | Post 1 | manual (modeled) | 1.02 min | Not modeled | Estimate, not a human time |
| 2026-12-25 | Job post tracker | Post 2 | manual (modeled) | 1.05 min | Not modeled | Estimate, not a human time |
| 2026-12-25 | Job post tracker | Post 3 | manual (modeled) | 1.03 min | Not modeled | Estimate, not a human time |
| 2026-12-25 | Job post tracker | Post 4 | manual (modeled) | 1.12 min | Not modeled | Estimate, not a human time |
| 2026-12-25 | Job post tracker | Post 5 | manual (modeled) | 1.25 min | Not modeled | Estimate, not a human time |
| 2026-12-25 | Job post tracker | Post 1 | tool (measured) | 1.30 ms | 0 | |
| 2026-12-25 | Job post tracker | Post 2 | tool (measured) | 1.65 ms | 0 | |
| 2026-12-25 | Job post tracker | Post 3 | tool (measured) | 1.37 ms | 0 | |
| 2026-12-25 | Job post tracker | Post 4 | tool (measured) | 1.37 ms | 0 | |
| 2026-12-25 | Job post tracker | Post 5 | tool (measured) | 1.39 ms | 2 | |
| 2026-12-25 | Job post tracker | All 20 posts | manual (modeled) | 18.2 min | Not modeled | Estimate, not a human time |
| 2026-12-25 | Job post tracker | All 20 posts | tool (measured) | 0.028 s | 23 of 120 fields | 80.8% field accuracy |
| 2026-12-25 | Job triage | All 24 posts | manual (modeled) | 14.2 min | Not modeled | Estimate, not a human time |
| 2026-12-25 | Job triage | All 24 posts | tool plus reading (modeled) | 7.2 min | 3 of 24 decisions | Round 1 |
| 2026-12-25 | Job triage | All 42 posts | manual (modeled) | 24.8 min | Not modeled | Estimate, not a human time |
| 2026-12-25 | Job triage | All 42 posts | tool plus reading (modeled) | 11.4 min | 2 of 42 decisions | Round 2, [eval results](../projects/agentic-workflow/results/eval-results.md). Both errors were in the 18 new posts. |
| 2026-12-25 | Job triage | 18 easier posts | agent (measured) | 1.46 s median | 0 of 18 decisions | Round 4, DeepSeek. Model time only |
| 2026-12-25 | Job triage | 24 harder posts | agent (measured) | 1.47 s median | 0 of 24 decisions | Round 4, DeepSeek. Model time only |
| 2026-12-25 | Job triage | 28 real posts | agent (measured) | 1.44 s median | 4 of 28 decisions | Round 4, DeepSeek. Model time only, [report](../projects/agentic-workflow/results/agent-eval-results.md) |

## Summary

Minutes saved per task = manual median − tool median.
Minutes saved per week = minutes saved per task × tasks per week.

| Project | Task | Manual median | Tool median | Saved per task | Tasks per week | Saved per week |
|---|---|---|---|---|---|---|
| Project 1 | Extract 6 fields from a job post | 0.91 min (modeled) | 1.36 ms (measured) | About 0.9 min (estimated upper limit) | Not measured | Not calculated |
| Project 2 | Triage one job post | 0.59 min (modeled average) | 0.27 min (modeled average, with reading) | About 0.3 min (estimated) | Not measured | Not calculated |

Project 2's saving covers the fixed rules. For the agent, only the model's own time was measured, not reading its answers, so no time saved is claimed.

With modeled checking and fixing included, the estimated saving for all 20 posts drops from 18.2 to 9.7 minutes (53.4%), or about 0.5 minutes per post.
