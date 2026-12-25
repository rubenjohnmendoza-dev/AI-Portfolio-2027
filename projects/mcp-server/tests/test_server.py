"""Placeholder test: calls the hello tool through an in-memory MCP client."""

import pytest
from mcp import Client

from server import mcp


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_hello():
    async with Client(mcp, raise_exceptions=True) as client:
        result = await client.call_tool("hello", {"name": "Ruben"})
    assert result.content[0].text == "Hello, Ruben!"
