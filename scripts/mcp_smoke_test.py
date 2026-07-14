import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "jarvis.mcp.terminal"],
    )

    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("TOOLS:", [tool.name for tool in tools.tools])

            result = await session.call_tool(
                "terminal",
                {"command": "pwd", "confirmed": True},
            )

            print("RAW RESULT:", result)

            if getattr(result, "content", None):
                first = result.content[0]
                text = getattr(first, "text", str(first))
                try:
                    print("PARSED:", json.loads(text))
                except Exception:
                    print("TEXT:", text)


if __name__ == "__main__":
    asyncio.run(main())
