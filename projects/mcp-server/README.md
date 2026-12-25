# Custom MCP Server

## What it does

Starter server with one `hello` tool. Real workflow tool: [TBD]

## Stack

- Python 3.13 (this project only), managed with uv
- Official MCP Python SDK (`mcp`) v2
- pytest

## Live demo or Loom link

[TBD]

### 60-second demo plan

- 0–10s: the problem: [TBD]
- 10–45s: Claude using the tool on a real example: [TBD]
- 45–60s: before/after result: [TBD]

## Problem it solves

[TBD]

## Business impact

| Metric | Before | After | How measured |
|---|---|---|---|
| Time per task | [TBD] | [TBD] | [TBD] |

## How to run

From this folder:

1. Install: `uv sync`
2. Test: `uv run pytest`
3. Start the server: `uv run python src/server.py`

The server talks over stdin/stdout, so it looks idle until an MCP client connects. Press Ctrl+C to stop it.

## What broke or what I learned

[TBD]. Use `templates/POSTMORTEM_TEMPLATE.md` for the full write-up.
