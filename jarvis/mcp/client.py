"""Dormant client helpers for future external MCP server integrations."""

from __future__ import annotations

import json
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def list_tools(server: StdioServerParameters) -> list[str]:
    """Return tool names offered by an explicitly configured MCP server."""
    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            response = await session.list_tools()
            return [tool.name for tool in response.tools]


async def call_tool(
    server: StdioServerParameters,
    tool_name: str,
    arguments: dict[str, Any],
) -> dict[str, Any]:
    """Call a tool on an explicitly configured external MCP server."""
    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments)

    if not getattr(result, "content", None):
        return {"raw": str(result)}

    first = result.content[0]
    text = getattr(first, "text", str(first))

    try:
        return json.loads(text)
    except (TypeError, json.JSONDecodeError):
        return {"text": text, "raw": str(result)}
