import json

from mcp.server.fastmcp import FastMCP

from tools.terminal_server import run_command

mcp = FastMCP("Jarvis")

@mcp.tool()
def terminal(command: str, confirmed: bool = False) -> str:
    """Run a shell command through the existing Jarvis terminal tool."""
    result = run_command(command, confirmed=confirmed)
    return json.dumps(result, ensure_ascii=False)

if __name__ == "__main__":
    mcp.run()
