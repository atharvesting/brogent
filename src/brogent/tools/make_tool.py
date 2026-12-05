from brogent.tools.tool_core import Tool, ToolError, InvalidToolArgumentError, user_prompt
from pathlib import Path
from functools import partial
from typing import Callable
import ast
import textwrap

MODULE_DIR = Path(__file__).resolve().parent
AGENT_MADE_TOOLS_PATH = MODULE_DIR / "agent_made" / "test.py"


def render(name: str, description: str, func: str, arguments: list) -> str:
    return (
        textwrap.dedent(func).strip()
        + "\n\n"
        + f"{name} = Tool(\n"
        + f"    name={name!r},\n"
        + f"    description={description!r},\n"
        + f"    func={name},\n"
        + f"    arguments={arguments!r},\n"
        + ")\n"
    )


def build_make_tool(
    tools: dict,
    agent_made_tools_path: str | Path = AGENT_MADE_TOOLS_PATH,
    on_register: Callable[[], None] | None = None,
) -> Tool:
    tools_path = Path(agent_made_tools_path)

    def _make_tool(
        name: str,
        description: str,
        func: str,
        arguments: list[tuple[str, str]],
        confirmation: Callable[[], None] | None = None,
    ) -> str:
        func_source = textwrap.dedent(func).strip()
        try:
            tree = ast.parse(func_source)
        except SyntaxError as e:
            raise ToolError("Syntax error(s) in the tool code provided. Check and try again.") from e

        functions = [
            node.name
            for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        if functions != [name]:
            raise InvalidToolArgumentError(
                f"Tool source must contain exactly one function named '{name}'. "
                f"Found: {functions or 'no functions'}."
            )

        if name in tools:
            raise InvalidToolArgumentError(
                f"A tool named '{name}' already exists. Choose a different name."
            )

        if confirmation is None:
            confirmation = partial(
                user_prompt,
                f"Agent proposes a custom tool {name}:\n{func_source}",
                f"Tool '{name}' rejected. ",
            )
        confirmation()

        new_source = render(name, description, func_source, arguments)
        try:
            ast.parse(new_source)
        except SyntaxError as e:
            raise ToolError("Generated tool code is invalid. Check and try again.") from e

        previous = tools_path.read_text(encoding="utf-8") if tools_path.exists() else ""
        if previous.strip():
            contents = previous.rstrip() + "\n\n\n" + new_source
        else:
            contents = "from brogent.tools.tool_core import Tool\n\n\n" + new_source

        tools_path.parent.mkdir(parents=True, exist_ok=True)
        tools_path.write_text(contents, encoding="utf-8")
        try:
            loaded = load_agent_tools(tools_path)
            new_tool = loaded[name]
        except Exception:
            tools_path.write_text(previous, encoding="utf-8")
            raise

        tools[name] = new_tool
        if on_register is not None:
            on_register()
        return f'Tool "{name}" created successfully'

    return Tool(
        name="make_tool",
        description="Create your own deterministic tools for specific tasks. Valid function in a string. Use 'make_tool' in the tool call to invoke tool creation.",
        func=_make_tool,
        arguments=[
            ("name", "str"),
            ("description", "str"),
            ("func", "str"),
            ("arguments", "list[tuple[str, str]]"),
        ],
    )


def load_agent_tools(path: Path) -> dict:
    if not path.exists() or not path.read_text(encoding="utf-8").strip():
        return {}

    namespace: dict = {"__name__": "brogent_agent_made", "__file__": str(path)}
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), namespace)

    return {
        value.name: value
        for value in namespace.values()
        if isinstance(value, Tool)
    }
