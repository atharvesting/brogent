from brogent.tools.tool_core import Tool, ToolResult, Result
from pathlib import Path
import ast
import re


def _make_tool(name: str, description: str, func: str, arguments: list[tuple[str, str]]):
    error_msg = ""
    if not isinstance(name, str):
        error_msg = f"name passed with incorrect datatype {type(name)}. Must be of str datatype"
    elif not isinstance(description, str):
        error_msg = f"description passed with incorrect datatype {type(description)}. Must be of str datatype"
    elif not isinstance(func, str):
        error_msg = f"func passed with incorrect datatype {type(func)}. Must be of str datatype"
    elif not isinstance(arguments, list):
        error_msg = f"arguments passed with incorrect datatype {type(arguments)}. Must be of list datatype"
    elif not name or not description or not func or not arguments:
        error_msg = "name, description, func, and arguments are required parameters and cannot be empty"

    if error_msg:
        return Result.fail(error_msg)

    try:
        ast.parse(func)

    except SyntaxError as e:
        return Result.fail("Syntax error(s) in the tool code provided. Check and try again.")

    user_confirmation = input(f"Agent proposes a custom tool {name}:\n{func}\n\nAccept? (Y/n) ").strip().lower()

    if user_confirmation[0] not in ("y", ""):
        user_reason = input(f"Provide reason for rejecting agent tool (recommended):\n\n")
        if not user_reason:
            user_reason = "Do not try to create the tool again."
        user_reason = f"Tool {name} rejected. " + user_reason
        return Result.fail(user_reason)

    with open("src/brogent/tools/agent_made/test.py", "a") as f:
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
