import sys
import subprocess as sp
import ast
from functools import partial
from typing import Callable

from brogent.tools.tool_core import Tool, ToolError, user_prompt

def _execute_python(
    code: str,
    timeout_seconds: int = 10,
    confirmation: Callable[[], None] | None = None,
) -> str:
    byte_limit = 100
    if len(code.encode('utf-8')) > byte_limit:
        raise ToolError(f"Provided code has been rejected. The provided code exceeds byte limit of {byte_limit}.")

    try:
        ast.parse(code)
    except SyntaxError as e:
        raise ToolError(f"SyntaxError on line {e.lineno}, column {e.offset}: {e.msg}") from e

    if confirmation is None:
        confirmation = partial(
            user_prompt,
            f"Agent wants to run the following code:\n{code}",
            "Code execution rejected.",
        )
    confirmation()

    try:
        result = sp.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            timeout=timeout_seconds
        )
        if result.returncode != 0:
            raise ToolError(
                "Faulty Python Code: " + result.stderr,
                stdout=result.stdout,
                exit_code=result.returncode,
            )

        return result.stdout

    except sp.TimeoutExpired as e:
        raise ToolError(
            f"Error: Code execution timed out after {timeout_seconds}.",
            exit_code=-1,
        ) from e

execute_python = Tool(
    name="execute_python",
    description="Run deterministic python code and return its output",
    func=_execute_python,
    arguments=[
        ("code", "str"),
        ("timeout_seconds", "int")
    ]
)
