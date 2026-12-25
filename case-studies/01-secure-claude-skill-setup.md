# Case study: Setting up Claude skills and MCP servers safely on Windows

Status: draft | Date: 25 December 2026

I directed this setup and approved each install. Claude Code ran the commands and read the third-party files, and I decided what to install from its reports.

## Problem

I wanted a Windows PC ready for Claude skills and MCP development. A skill can tell an AI agent to run commands and read files, so installing one from an unknown author is a security decision.

I started with setup instructions for a skill called `gitseff/repo-check`. Git was missing from my PC, and the repository returned a 404 error.

## Constraints

- One Windows 11 PC, and the system Python was 3.14.
- No running code from a repository before it was scanned and reviewed.
- No tokens or passwords saved in project files.
- No swapping in a different repository without my decision.

## Approach

1. **Fixed the missing tool, then retested.** After I installed Git, the repository still couldn't be reached. It also returned 404 when I was signed in to GitHub. Git was not the cause, so I stopped trying to install it.
2. **Chose an alternative on purpose.** `Hamido212/repo-check` has a similar name but a different owner. I treated it as a new, untrusted project.
3. **Scanned before installing.** The scanner passed it with 6 medium warnings and no high or critical ones. The skill's instructions and its login, network and program-launching code were then read as text. The full script was not read line by line.
4. **Installed one exact version.** I installed commit `6ca622a` and checked that the installed files matched that commit on GitHub.
5. **Turned down a second tool.** `claude-code-repo-audit` scanned as unsafe, with 5 high findings. Windows Defender also blocked one of its files as a trojan. The flagged files looked like deliberate test samples, not an attack, but I didn't need the tool enough to override Defender.
6. **Built the workspace.** I added four MCP servers and a small Python MCP server with one test tool.

## Architecture

| Part | How it is set up |
|---|---|
| Skill | `repo-check`, fixed at commit `6ca622a` |
| Filesystem MCP | Runs locally, limited to the portfolio folder |
| Playwright MCP | Runs locally, for browser testing |
| Fetch MCP | Runs locally through `uvx` on Python 3.13 |
| GitHub MCP | GitHub's hosted server, connected in read-only mode |
| My MCP server | Python 3.13 managed by `uv`, official MCP Python SDK v2, one `hello` tool during this setup. A job post tool was [added later](../projects/mcp-server/README.md) |

I used Python 3.13 for the project as a precaution, because some packages may not support 3.14 yet. I did not hit a 3.14 package failure myself.

## Security & observability

- **Secrets:** the GitHub login stays in Windows' credential store. A small script gets it from GitHub CLI at connection time, so no token is saved in the project.
- **Least access:** the GitHub server can only read, and the filesystem server can only reach one folder.
- **Fixed versions:** the three local servers use exact package versions.
- **Checks:** a short script started each server and asked for its list of tools.
- **Not done yet:** there is no ongoing logging or monitoring.

## Results (metrics)

| Metric | Result |
|---|---|
| Unknown skills or plugins installed without a scan and review | 0 |
| Third-party repositories scanned | 2 (1 installed, 1 turned down) |
| MCP servers that answered a direct test | 4 of 4 |
| Tests passing in the starter project | 1 of 1 |
| Total setup time | [TBD] |
| Time to review one skill, by hand / with tools | [TBD] / [TBD] |

## Lessons learned

- **A missing tool and a missing repository are separate problems.** Fixing the first didn't fix the second.
- **An exit code needs context.** The scanner crashed on Windows while deleting its own temporary Git files and returned code 1, the same code it uses for "unsafe". Scanning a local copy gave a real result.
- **A scan supports a decision but doesn't make it.** A pass is not proof of safety, and a fail can come from harmless test samples.
- **A passing test can miss the real environment.** All four servers passed a direct test, but Fetch didn't connect when Claude first opened the workspace. The app had started before `uv` was installed, so it couldn't find `uvx`. The config was correct. After I restarted the app, Fetch connected and successfully loaded a test page.

## Links

- Installed skill: [Hamido212/repo-check at 6ca622a](https://github.com/Hamido212/repo-check/tree/6ca622adea55f8e02c90a8e3f7b0e7ceba7d2065)
- Scanner: [agentic-skills-manager](https://pypi.org/project/agentic-skills-manager/)
- Code: [TBD]
- Demo: [TBD]
- Postmortem: [TBD]
