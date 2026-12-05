from brogent.tools.tool_core import Tool, ToolResult, Result
from pathlib import Path
import ast
import re

AGENT_MADE_TOOLS_PATH = "src/brogent/tools/agent_made/test.py"

def _make_tool(name: str, description: str, func: str, arguments: list[tuple[str, str]]):
    try:
        ast.parse(func)

    except SyntaxError as e:
        return Result.fail("Syntax error(s) in the tool code provided. Check and try again.")

    user_confirmation = input(f"Agent proposes a custom tool {name}:\n{func}\n\nAccept? (Y/n) ").strip().lower()

    if user_confirmation not in ("y", ""):
        user_reason = input(f"Provide reason for rejecting agent tool (recommended):\n\n")
        if not user_reason:
            user_reason = "Do not try to create the tool again."
        user_reason = f"Tool {name} rejected. " + user_reason
        return Result.fail(user_reason)

    with open(AGENT_MADE_TOOLS_PATH, "a") as f:
        f.write(f"""

{func}

{name} = Tool(
    name="{name}",
    description="{description}",
    func={name},
    arguments={arguments}
)
""")

    return Result.success(f"Tool \"{name}\" created successfully")


make_tool = Tool(
    name="make_tool",
    description="Create your own deterministic tools for specific tasks. Valid function in a string. Use 'make_tool' in the tool call to invoke tool creation.",
    func=_make_tool,
    arguments=[
        ("name", "str"),
        ("description", "str"),
        ("func", "str"),
        ("arguments", "list[tuple[str, str]]")
    ]
)

def load_agent_tools(path: Path) -> dict:
    if not path.exists() or not path.read_text(encoding="utf-8").strip():
        return {}

    namespace: dict = {"__name__": "brogent_agent_made", "__file__": str(path)}
    exec(compile(path.read_text(encoding="utf-8)"), str(path), "exec"), namespace)

    return {
        value.name: value
        for value in namespace.values()
        if isinstance(value, Tool)
    }
