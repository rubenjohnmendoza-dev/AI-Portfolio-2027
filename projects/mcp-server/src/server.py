"""Minimal MCP server with one hello-world tool."""

from mcp.server import MCPServer

mcp = MCPServer("portfolio-mcp-server")


@mcp.tool()
def hello(name: str = "world") -> str:
    """Return a greeting. Replace this with a real workflow tool."""
    return f"Hello, {name}!"


if __name__ == "__main__":
    mcp.run()
