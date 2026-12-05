from typing import TypedDict, Callable
import functools
from abc import ABC
import inspect
import typing
import json

"""
New tool design philosophy:
- Each function should simply return its result.
- The function is wrapped by a validator that checks for argument type validity by checking against type hints.
- The return value of the function is wrapped by __call__() which parses it and returns the appropriate ToolResult.
"""

class ToolResult(TypedDict):
    success: bool
    stdout: str
    stderr: str
    exit_code: int

class ToolError(Exception):
    """An expected tool failure, optionally carrying partial output."""
    def __init__(self, message: str, stdout: str = "", exit_code: int = 1):
        super().__init__(message)
        self.stdout = stdout
        self.exit_code = exit_code

class InvalidToolArgumentError(Exception):
    """The agent has provided invalid arguments for the given tool."""

class UserRejectionError(ToolError):
    """The user rejects the proposed Python code for execution."""

def validate_arguments(func):

    # Inspect once only at decoration time, not every call
    sig = inspect.signature(func)

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            bound = sig.bind(*args, **kwargs)
            bound.apply_defaults()
        except TypeError as e:
            raise e

        for param, arg in bound.arguments.items():
            expected_type =  sig.parameters[param].annotation
            if expected_type is inspect.Parameter.empty or expected_type is typing.Any:
                continue
            # Only check plain runtime types; skip generics like list[str] / Optional[str].
            if not isinstance(expected_type, type):
                continue
            if not isinstance(arg, expected_type):
                raise InvalidToolArgumentError(f"Incorrect argument type. Provided for {param}: {type(arg)}. Expected: {expected_type}")

        return func(**kwargs)

    return wrapper


# def tool(func):
#     @functools.wraps
#     def wrapper(**kwargs):
#         sig = inspect.signature(func)
#         for param, arg in kwargs.items():
#             if not isinstance(arg, sig.parameters[param].annotation):
#                 return Result.fail()
#         result = func(**kwargs)
#         return result
#     return wrapper


class Tool(ABC):
    def __init__(self, name: str, description: str, func: Callable, arguments: list):
        self.name = name
        self.description = description
        self.arguments = arguments
        self.signature = inspect.signature(func)
        self.func = validate_arguments(func)

    def _normalize(self, out):
        if isinstance(out, dict) and set(out) == {"success", "stdout", "stderr", "exit_code"}:
            return out
        if out is None:
            return Result.success(f"Tool call for '{self.name}' was successful.")
        if isinstance(out, str):
            return Result.success(out)
        return Result.success(json.dumps(out, default=str))

    def __call__(self, **kwargs) -> ToolResult:
        try:
            result = self.func(**kwargs)
        except ToolError as e:
            return Result.fail(str(e), e.exit_code, e.stdout)
        except Exception as e:
            return Result.fail(f"Tool '{self.name}' crashed: {type(e).__name__}: {e}")
        return self._normalize(result)

    @staticmethod
    def tools_to_str(tools: list["Tool"]) -> str:
        r = ""
        for t in tools:
            args_str = ", ".join([
                f"{arg_name}: {arg_type}" for arg_name, arg_type in t.arguments
            ])

            r += f"{t.name}: Description: {t.description}, Arguments: {{{args_str}}}\n"

        return r


class Result:
    def success(stdout: str) -> ToolResult:
        return {
            "success": True,
            "stdout": stdout,
            "stderr": "",
            "exit_code": 0
        }

    def fail(stderr: str, exit_code: int = 1, stdout: str = "") -> ToolResult:
        return {
            "success": False,
            "stdout": stdout,
            "stderr": stderr,
            "exit_code": exit_code
        }


def user_prompt(prompt: str, failure_msg: str) -> bool:
    user_confirm = input(f"{prompt}\n\nAccept? (Y/n) ").strip().lower()

    if user_confirm not in ("y", ""):
        user_reason = input(f"Provide reason for rejection (recommended):\n\n")
        if not user_reason:
            user_reason = "Do not try this again."
        user_reason = failure_msg + user_reason
        raise UserRejectionError(user_reason)

    return True
