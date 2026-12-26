# Postmortem: Gatekeeper MCP

Date: 26 December 2026 | Project: [Gatekeeper MCP](02-gatekeeper-mcp.md)

## Context

Phase 1 had tested rules but no server. Phase 2 added two Cloudflare Workers, a database, sign-in and a page where a person confirms each decision. Phase 3 protected the public demo.

No real data was involved, and no misuse was seen. These problems were found during the work.

## What failed

| # | Problem | Effect |
|---|---|---|
| 1 | Package names had changed | The planned test package had been replaced, and the single-Worker sign-in pattern was now the older style |
| 2 | The approval tool's contract changed | 10 of 123 Phase 1 tests failed, because a decision now needs a person's confirmation |
| 3 | Five broken controls went unnoticed by the tests | Three in Phase 2 and two in Phase 3. The controls worked, but nothing proved it |
| 4 | Request logging recorded full URLs | A sign-in callback URL contains a one-time code. Logging was on for the first deployment |
| 5 | The consent page described itself wrongly | It called Gatekeeper's own approval page an app that "registered itself" and wasn't verified |
| 6 | The first public demo had an open sign-in and no rate limits | Anyone with the link could act as the approver, or fill the log |
| 7 | A live test seemed to show a broken rate limiter | 40 wrong codes got through a limit of 10. The conclusion was wrong, but it changed the design |

## How I diagnosed it

1. **Names:** by reading Cloudflare's current documentation before writing code.
2. **Contract:** the failing tests were exactly the ones that decide an approval, so the failures were expected.
3. **Tests:** by breaking one control at a time and running the tests again.
   - Two sign-in checks were tested with a fake code, which would have been refused anyway.
   - A database rule was only tested together with another rule.
   - Later, the new access pass expired at the same moment as the session, which hid a broken session check.
   - The access code limit was tested up to its reset, but not after it.
4. **Logging:** by asking what each log line would contain, before writing the documentation.
5. **Wording:** by clicking through the page in a real browser. The tests hadn't checked that sentence.
6. **Open demo:** it was a listed limit. I decided it wasn't acceptable on a public address.
7. **Rate limiter:** even a strict counter let 27 through, which is impossible for one address. A check showed that the internet connection used at least three public addresses, and limits are kept for each one.

## Options considered

For the public demo:

| Option | Pros | Cons |
|---|---|---|
| Leave it open | Easiest to try | Anyone can be the approver |
| Keep it offline | Safest | Nobody can try it |
| Access code and rate limits | Can be shared, and closed quickly | Still doesn't prove who someone is |
| Real company sign-in | The right answer for real use | Needs an outside account and secrets |

## Decision and trade-offs

Access code and rate limits. It suits a demo with invented data. The cost is that visitors must ask for the code, and the sign-in still isn't proof of identity.

## Fix

- The replaced names are listed in the project's [ADR 0001](https://github.com/rubenjohnmendoza-dev/gatekeeper-mcp/blob/main/docs/adr/0001-domain-first-and-two-workers.md).
- The 10 tests now confirm a decision first. Three of them also expect the new audit event.
- The five weak tests were rewritten. The sabotage script is now part of the repository.
- Request logging is off. The code in such a URL works once, and is useless without a second secret kept in the browser's cookie.
- The wording is fixed and has a test.
- The demo went offline, then came back with an access code and limits.
- The live limit test now uses one connection and confirms that the address stays the same. It let exactly 10 codes through. The strict counter stayed, because Cloudflare documents its standard limiter as approximate and separate for each location.

## What I would do differently

- Run the sabotage checks as each control is added, not at the end.
- Decide what the logs may contain before the first deployment.
- Check what a live test really measures before acting on it.
- Never put a sign-in without a password on a public address, even for a few minutes.

## Evidence

- `npm test`, `npm run sabotage` and `npm run check-limits` in the [repository](https://github.com/rubenjohnmendoza-dev/gatekeeper-mcp)
- Commits [`84dee1c`](https://github.com/rubenjohnmendoza-dev/gatekeeper-mcp/commit/84dee1c) (contract change) and [`8d3285e`](https://github.com/rubenjohnmendoza-dev/gatekeeper-mcp/commit/8d3285e) (demo taken offline)
