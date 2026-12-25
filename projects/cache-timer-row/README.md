# Cache Timer Row

## What it does

A Claude Code mod that adds a row above the prompt. It counts down to when the session's prompt cache expires, and has buttons to keep the cache warm: **Off**, **2 hours** or **5 hours**.

## Stack

- TypeScript (TSX), Claude Code function hooks (needs 2.1.337 or later; developed on 2.1.358)
- No dependencies

## Live demo or Loom link

[TBD]. Plan: [60-second demo script](../../demos/project-3-demo-script.md)

## Problem it solves

Claude Code keeps a conversation in a prompt cache. On a subscription it lasts one hour. After a longer break, the next message has to write the whole conversation to the cache again, which uses more of the plan than reading it.

## Business impact

| Metric | Before | After | How measured |
|---|---|---|---|
| Time saved per break | [TBD] | [TBD] | [TBD] |
| Tokens re-written after a break of over 1 hour | [TBD] | [TBD] | [TBD] |

## How to use

| Button | Command | Effect |
|---|---|---|
| Off | `/cache-timer off` | The cache expires normally |
| 2 hours | `/cache-timer 2h` | Kept warm for 2 hours from now |
| 5 hours | `/cache-timer 5h` | Kept warm for 5 hours from now |
| | `/cache-timer` | Shows the countdown, pings and tokens read |

Keep-warm is off by default and is set per session.

| Look | Meaning |
|---|---|
| 🔥 on a dark orange row | Keep-warm is on (2 or 5 hours) |
| 💤 on a dark blue-gray row | Keep-warm is off |

The row stays on one line. In a narrow window the details are cut short and the buttons keep their size.

## How it works

- **Countdown:** Claude Code reports when the cache expires. The row uses that figure instead of estimating it.
- **Ping:** 8 minutes before expiry (52 minutes into the hour), `$.model.fork` sends the conversation again outside the chat with a one-line question. That reads the cache and restarts its hour. While you are away, a 2-hour window needs 2 pings and a 5-hour window needs 5.
- **State:** the mode, end time and ping count are kept in `$.store`, per session. Turning it off deletes the record.

### Usage and safety

- **Pings count toward your usage.** Each one reads the whole conversation from the cache, so its cost grows with the conversation.
- It never writes a message in the chat.
- It never pings an expired cache or a five-minute cache.
- If a ping finds the cache already gone, keep-warm turns itself off.
- It runs no shell commands, reads no files and makes no network calls of its own.

### Limits

- The app must stay open and the PC awake.
- After an app restart, keep-warm waits for your next message before it can ping.

## How to run

1. Test it: `claude plugin test projects/cache-timer-row`
2. Validate it: `claude plugin validate projects/cache-timer-row/.claude-plugin/plugin.json`
3. Add the local marketplace, from the repository root: `claude plugin marketplace add ./projects/cache-timer-row`
4. Install it: `claude plugin install cache-timer-row@cache-timer-row`
5. Run `/reload-plugins` in an open session.

Installed this way, Claude Code reads the mod from this folder. Edits take effect at the next reload, and moving the folder breaks the install.

## What broke or what I learned

See the [postmortem](POSTMORTEM.md).
