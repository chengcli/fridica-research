"""Exercise the installed wheel and MCP protocol in a disposable project without a daemon."""
import asyncio
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def check(folder: Path):
    program = shutil.which("fridica-research")
    assert program
    args = ["sprint", "-p", str(folder / "study.toml")]

    def invoke(*command):
        return json.loads(subprocess.check_output([program, *args, *command], cwd=folder))

    invoke("init")
    assert not invoke("validate")["eligible_for_live_checks"]
    assert "wake.sh" in invoke("schedule")["service"]
    skills = invoke("install", "--client", "claude", "--directory", str(folder / "skills"))["skills"]
    assert len(skills) == 4 and all((Path(p) / "SKILL.md").is_file() for p in skills)
    assert (folder / "skills/fridica-research/assets/round.md").is_file()
    item = invoke("capture", "research", "Question?", "--source", "fixture", "--test", "control")
    server = StdioServerParameters(command=program, args=[*args, "mcp"])
    async with stdio_client(server) as streams:
        async with ClientSession(*streams) as client:
            await client.initialize()
            tools = (await client.list_tools()).tools
            assert {t.name for t in tools} == {"sprint_status", "preview_wake"}
            reply = await client.call_tool("sprint_status", {})
            assert not reply.isError and reply.structuredContent["items"] == [item]


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="installed sprint ") as tmp:
        asyncio.run(asyncio.wait_for(check(Path(tmp)), timeout=60))
    print("Verified wheel resources and read-only MCP round trip.")
