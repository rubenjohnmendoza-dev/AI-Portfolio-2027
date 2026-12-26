# Project 3 demo script: the agent and the approval gate (60 seconds)

All data is invented. This demo needs no server, account or key.

## Before you record

In the [gatekeeper-mcp](https://github.com/rubenjohnmendoza-dev/gatekeeper-mcp) folder:

1. Run `npm install`.
2. In PowerShell, hide your username and clear the screen:

   ```powershell
   function prompt { "> " }; Clear-Host
   ```

3. Open the [eval results](https://github.com/rubenjohnmendoza-dev/gatekeeper-mcp/blob/main/agent/results/README.md) in a browser.
4. Check that no name, folder path, email or key is visible.

## Script

| Time | Show | Say |
|---|---|---|
| 0–10s | The harness diagram in the README | "I let an AI agent use my approval server. It can read and propose. It has no tool that approves." |
| 10–30s | Run `npm run -s agent:proof -- mock-propose` | "This plays the whole path with a scripted agent. Signed in as the approver, it tries three ways to approve and is refused each time. The person's token works once." |
| 30–45s | The task success table | "With DeepSeek, it got 90% on tasks I held back, against 40% for keyword rules. It never tried to go around the gate." |
| 45–55s | "What the model got wrong" | "It also proposed a fix when two accounts didn't match. That's why a person reads the original facts." |
| 55–60s | The 95% interval column | "It's a small, invented test set, and the page says so." |

Say that the agent in the terminal is a script. The DeepSeek numbers come from the saved results.
