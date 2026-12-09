from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
UPSTREAM_SOURCE = "git+https://github.com/Taxuspt/garmin_mcp@8358db9d56a519317652468096f88cf0877d0988"
UPSTREAM_READ_TOOLS = (Path(__file__).parent / "upstream_read_tools.txt").read_text().split()
SERVER_NAME = "garmin"

SERVER_COMMANDS = {
    "upstream": ["uvx", "--python", "3.12", "--from", UPSTREAM_SOURCE, "garmin-mcp"],
    "ours": ["uv", "run", "--directory", str(REPOSITORY_ROOT), "garmin-codemode-mcp"],
}
ALLOWED_TOOLS = {
    "upstream": UPSTREAM_READ_TOOLS,
    "ours": ["search", "describe", "execute"],
}


def allowed_tool_option(arm: str) -> str:
    return ",".join(f"mcp__{SERVER_NAME}__{tool}" for tool in ALLOWED_TOOLS[arm])


def mcp_config(arm: str) -> dict:
    command, *args = SERVER_COMMANDS[arm]
    return {"mcpServers": {SERVER_NAME: {"type": "stdio", "command": command, "args": args}}}
