import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def _server_params() -> StdioServerParameters:
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "jarvis.mcp.terminal"],
    )


async def list_tools() -> list[str]:
    async with stdio_client(_server_params()) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            response = await session.list_tools()
            return [tool.name for tool in response.tools]


async def call_tool(tool_name: str, arguments: dict) -> dict:
    async with stdio_client(_server_params()) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments)

            if not getattr(result, "content", None):
                return {"raw": str(result)}

            first = result.content[0]
            text = getattr(first, "text", str(first))

            try:
                return json.loads(text)
            except Exception:
                return {"text": text, "raw": str(result)}


def run_demo() -> None:
    async def _main():
        tools = await list_tools()
        print("TOOLS:", tools)

        result = await call_tool("terminal", {"command": "pwd", "confirmed": True})
        print("PWD RESULT:", result)

    asyncio.run(_main())


if __name__ == "__main__":
    run_demo()
