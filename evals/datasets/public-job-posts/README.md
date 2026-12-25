# Public job-post benchmark

28 real remote job posts, frozen on 25 December 2026. They test whether the triage in [Project 2](../../../projects/agentic-workflow/README.md) works on posts nobody wrote for it.

**Main limitation: the labels were written in this repository with the rubric below, not by an external panel.** Claude Code read every post and labelled it, directed by the repository owner. A second labeller could disagree, most likely on the 6 posts marked `judgement_call`.

## What is here

| File | Shared? | Contents |
|---|---|---|
| `manifest.jsonl` | Yes | Source link, title, location, retrieval date, SHA-256 of the text, label and reason |
| `posts.local.jsonl` | No, ignored by Git | The post text used in the evals |

The text isn't shared because it belongs to the employers, and the job boards don't allow wholesale reposting. The evals check each text against its SHA-256, so the set can't change unnoticed. Without the text file, the evals skip this set.

## Sources

[Himalayas](https://himalayas.app), [Remote OK](https://remoteok.com), [Remotive](https://remotive.com), [Jobicy](https://jobicy.com) and [Arbeitnow](https://www.arbeitnow.com), through their free public APIs. LinkedIn wasn't used. Each manifest row links to its original post, which may have closed since.

## How posts were picked

[build_public_dataset.py](../../build_public_dataset.py) picked them, before anyone had read a post's text:

1. It collected 439 unique posts from the general feeds and from searches for AI, agent, MCP, automation and forward-deployed roles.
2. It sorted them by a hash of the link, kept English posts, and allowed one post per company.
3. It took the first 12 target titles open worldwide, the first 8 target titles limited to some places, and 8 other jobs, 2 from each general board.

A target title has a subject word, such as "AI" or "automation", and a building word, such as "engineer". The set is therefore richer in target roles than a normal job feed.

## Sanitizing

- The listed company name was replaced with `[company]`. Product names and other brands can remain in the unshared text.
- Emails, links and phone numbers were removed.
- Remote OK adds a line with a code made from the reader's IP address. It was removed.
- Each post starts with its title and the board's location, written as `Role:` and `Location: Remote (...)`.

## Label rubric

The labels follow the same rules as the other sets, in the [eval plan](../../../projects/agentic-workflow/eval-plan.md#label-rules):

| Label | Rule |
|---|---|
| `shortlist` | Fully remote with no location limit, mainly building AI, automation or MCP systems, asks for 5 years or less, and still open |
| `review` | Fits at least partly, but a person must decide |
| `reject` | Not fully remote, closed, or the main work is unrelated |

Real posts needed more detail. These points were settled before any run:

- **Location:** the board's location counts. A preferred time zone isn't a limit. Named countries, required citizenship and unclear travel are, so they mean `review`.
- **Building:** the main duties are making AI, automation or MCP software.
- **Related, so `review`:** technical work next to it, such as AI security, test automation, data pipelines, AI infrastructure support, or product work where AI is one part.
- **Unrelated, so `reject`:** no AI, automation or data engineering in the duties, or people management instead of hands-on work. An employer that sells AI doesn't make a job related.
- **Years:** the lowest number asked for counts, so "5+" is within the limit.

## Balance

| Label | Posts |
|---|---|
| `shortlist` | 4 |
| `review` | 17 |
| `reject` | 7 |

Real posts are mostly limited to some countries, so most are `review`. Two things follow:

- Always answering `review` would score 61%. Compare accuracy with that, not with 33%.
- With only 4 good fits, one decision moves recall by 25 points. Treat precision and recall here as rough.
