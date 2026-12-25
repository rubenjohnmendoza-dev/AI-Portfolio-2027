# Postmortem: a layout conflict that did not exist

Date: 2026-12-25 | Project: Cache Timer Row

## Context

Another mod already drew a button above the prompt. The plan was to add a cache countdown there without hiding it.

## What failed

A review of two published mods concluded that they would hide each other, because neither passed the row on with `next(e)`. That was wrong, and it was the main reason given for building this mod.

## How I diagnosed it

1. The Claude Code 2.1.358 type definitions say `AbovePrompt` is "asked once for each plugin that hooks it", and that Claude Code stacks the rows.
2. A test with two separate rows showed both on screen without any `next(e)` code.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Install the published mod | Already built and used by others | Can send a visible chat message after a restart |
| Build this mod | Off / 2 h / 5 h buttons, never writes in the chat | More code to maintain |

## Decision and trade-offs

Build it, for the buttons and the no-chat rule rather than for the layout. After a restart it waits for a message instead of pinging, so the cache can expire then.

## Fix

- The row still calls `next(e)` and keeps real content drawn beneath it, but skips Claude Code's empty placeholder.
- The first test for this passed even with the code removed. It was split in two, and one now fails when that code is taken out.

## What I would do differently

- Read the API definitions before reporting a conflict from source code alone.
- Break the code on purpose to check that each safety test can fail.

## Evidence

- [Tests](tests/register.test.tsx): 20 pass. Eight deliberate breaks (ping timing, cold cache, five-minute cache, session mix-up, row content, icon and color, one-line layout, text contrast) each make at least one test fail.
- On-screen check with the other mod: both rows visible in the Claude desktop app, confirmed by eye on 2026-12-25 (version 0.2.0)
- Real ping in a live session: [TBD]
