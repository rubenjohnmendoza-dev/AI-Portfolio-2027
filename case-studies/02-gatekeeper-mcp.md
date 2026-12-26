# Case study: Gatekeeper MCP, an AI assistant that can't approve its own work

Date: 26 December 2026

I directed this project with Claude Code. I set the requirements, the limits and what counted as done, and approved each phase. Claude Code wrote and tested the code.

## Problem

An AI assistant that can look up a problem is useful. One that can also approve a refund is a risk. It might be fooled by text it reads, or act before anyone agrees.

The example is a fictional logistics team. A coordinator proposes a fix for a damaged or lost shipment, and a shift lead has to approve it. When that happens in chat, nobody can show later who agreed to what, and two people can carry out the same fix. All data is invented.

## Constraints

- The assistant connects over the internet, so sign-in and permissions have to be real.
- An assistant must not be able to approve, even when an approver is signed in to it.
- Changing the audit log must leave evidence.
- No secrets, real people or client data in the repository.
- Every security claim needs a test that fails when the control is removed.

## Approach

1. **Rules first.** Access, approvals and the audit chain were built and tested in plain TypeScript, before any server existed.
2. **Then the platform.** Two Cloudflare Workers and a D1 database were added around those rules, following Cloudflare's current documentation.
3. **Then the public demo.** The first version had an open sign-in and no rate limits, so I took it offline. It came back with an access code and limits.
4. **Break it on purpose.** A script removes one control at a time and checks that a test notices.

## Architecture

```mermaid
flowchart LR
    C["AI assistant"] -- "OAuth" --> A["gatekeeper-auth<br/>access code, sign-in,<br/>consent, tokens"]
    C -- "/mcp + token" --> M["gatekeeper-mcp<br/>6 tools, approval page"]
    P["Approver's browser"] -- "sign in" --> A
    P -- "approve or reject" --> M
    M -- "private token check" --> A
    M --- D[("D1: records<br/>and audit log")]
    M --- K[("KV: copy of<br/>audit head")]
```

**Two Workers.** One issues tokens and can't read the database. The other handles untrusted input and can't issue tokens. A private binding joins them.

**A person confirms each decision.** `decide_approval` needs a one-time token that only the approval page can issue. The page has its own sign-in, and the assistant's token doesn't work there. The confirmation is tied to one approver, one approval and one decision, and lasts five minutes.

**An audit log that shows changes.** Each event includes the hash of the one before. The database refuses edits and deletions. The newest position is also kept in a separate row and in a second storage system, so removing the latest events shows up too.

## Security & observability

- **Two checks on every call:** the user's role and the token's permissions must both allow it.
- **Context harvesting:** each tool accepts a fixed list of fields. A call that adds `chat_history` or `system_prompt` is refused and recorded, without its contents.
- **Free text is limited:** a reason can have 200 characters, is cleaned of invisible characters, and never enters the audit log.
- **Access code:** nobody sees the demo users without it. If it isn't set, nobody can sign in. Changing it ends every session.
- **Rate limits for each address and route, per minute:** 10 access code attempts, 60 requests to other sign-in routes, and 120 to the MCP server. The first is counted exactly. The others are approximate flood limits.
- **Logs hold event names only.** There are no tokens, codes or user text. There are no metrics or alerts yet.

## Results (metrics)

Measured on 26 December 2026.

| Metric | Result | How measured |
|---|---|---|
| Automated tests | 226 of 226 pass | Domain rules in Node. Both Workers and the database in Cloudflare's local runtime |
| Broken controls caught | 59 of 59 | `npm run sabotage` breaks one control at a time |
| Threats linked to a named test | 23 | A test fails if a name doesn't exist |
| Access code guesses let through, live | 10, then refused | 30 wrong codes from one address |
| Requests to `/mcp` let through, live | 139, against a limit of 120 | One address over one connection |
| Full flow on the deployed site, with the access code | All 8 steps passed | A script that plays both users. The passing run retried one network connection, and an earlier attempt stopped partway with nothing approved |
| Time saved | [TBD] | Needs a baseline from a real team |

## Real limits

- **The demo sign-in proves nothing about identity.** Anyone with the access code can pick any demo user. The human check is only as strong as the sign-in, and real use needs a company login. That is documented, not built.
- **Flood limits are approximate** and counted separately in each Cloudflare location.
- **The access code is shared.** It can't be withdrawn from one person without changing it for everyone.
- **Full access to the Cloudflare account beats the audit log.** Both copies of its head live in that account.
- **The assistant writes the reason for a decision,** and the approver doesn't see it on the page.
- **"Resolved" records a decision.** No refund or shipment is triggered.
- **These tests cover the rules,** not how well an assistant uses the tools. That was measured afterwards, in the [agent case study](03-gatekeeper-agent-evals.md).

## Lessons learned

- **A passing test can be passing for the wrong reason.** Five sabotage checks got past the tests at first. The [postmortem](02-gatekeeper-mcp-postmortem.md) explains why.
- **Check the test before blaming the system.** My first live test seemed to show a broken rate limiter. The test was at fault, because my internet connection was using three addresses.
- **Put the rule where it can't be skipped.** The decision function itself requires a confirmation, so no new interface can forget to ask.
- **Read the current documentation.** Three names I expected had changed.

## Links

- Code: [gatekeeper-mcp](https://github.com/rubenjohnmendoza-dev/gatekeeper-mcp)
- Live MCP endpoint: `https://gatekeeper-mcp.rubenmendoza.workers.dev/mcp`. It needs an access code, available on request.
- Demo: [60-second script](../demos/project-3-demo-script.md)
- Postmortem: [what went wrong](02-gatekeeper-mcp-postmortem.md)
