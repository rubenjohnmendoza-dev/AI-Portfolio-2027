# Project 3 demo script: Gatekeeper MCP (60 seconds)

All data is invented. Record the local version, so that the access code for the public demo never appears.

## Before you record

In the [gatekeeper-mcp](https://github.com/rubenjohnmendoza-dev/gatekeeper-mcp) folder:

1. Follow steps 1 to 5 of its README quickstart, so that both servers are running.
2. Put the demo back to its starting point: `npm run demo:reset`
3. Create a proposal that waits for approval:

   ```powershell
   npm run -s demo -- http://localhost:8787/mcp --propose-only
   ```

4. Open the link it prints. Enter the local access code from `.dev.vars`, and stop at the page with the three demo users.
5. In PowerShell, hide your username and clear the screen:

   ```powershell
   function prompt { "> " }; Clear-Host
   ```

6. Record one window at a time. Check that no name, folder path or email is visible.

## Script

| Time | Show | Say |
|---|---|---|
| 0–10s | The table of tools in the README | "An AI assistant that can propose a refund is useful. One that can approve it is a risk. Gatekeeper keeps those apart." |
| 10–25s | Run `npm run -s demo -- http://localhost:8787/mcp`. Point at `confirmation_required` | "This runs the whole flow. The approver's own assistant tries to approve and is refused, because no person has confirmed it." |
| 25–45s | In the browser, pick Ines Varga, press **Allow**, then **Approve** | "So the approver opens this page, checks the facts and decides. They get a token that works once, for this decision only." |
| 45–55s | The last two lines in PowerShell | "Using a token twice is refused. Every step is in an audit log that shows if someone changes it." |
| 55–60s | The Limitations section | "The demo sign-in isn't real identity, and the README says so." |

## Backup

If the live run fails, show `npm test`. It needs no server, account or secret.

After recording, reset the demo again with `npm run demo:reset`.
