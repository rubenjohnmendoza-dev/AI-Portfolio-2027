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

- [agent-eval-results.md](../projects/agentic-workflow/results/agent-eval-results.md)
- [cli-demo-output.md](cli-demo-output.md#with-the-agent)

| Time | Show | Say |
|---|---|---|
| 0–10s | The two decisions table in the CLI demo | "Most of the time spent on job posts goes on reading ones that don't fit. This agent sorts them for me." |
| 10–25s | Post `a24` in that table | "The keyword rules shortlisted this one. The agent noticed that remote only lasts a month." |
| 25–40s | The trace line, then run the command below | "Code checks every quote and decision, and logs the cost. If a model invents a quote, it is sent back. If it keeps failing, fixed rules take over." |
| 40–60s | The Real public posts table in the eval results | "On 28 real posts it got 86% right, against 61% for the rules. It missed my 90% target for shortlist precision, at 67%, and I documented why." |

Command, which needs no key:

```powershell
uv run --frozen --directory projects/agentic-workflow pytest -q
```

## Numbers to get right

| | Project 1 | Project 2 |
|---|---|---|
| Quality | 80.8% of fields right on 20 posts | 86% of decisions right on 28 real posts |
| Weak spot | Tables and chatty posts | Shortlist precision, 67% against a 90% target |
| Time saved | Estimated 53% | Estimated 54% with the fixed rules. Not estimated for the agent |

If you mention time saved, say "estimated". It is modeled from text length, not timed.

Don't run the benchmark or eval scripts just before recording. They overwrite the results files, and the runtimes change slightly.

## After recording

1. Watch each video once. Check for names, paths, emails and notifications.
2. Add the two video links to the project READMEs.
