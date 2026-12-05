from typing import TypedDict, Callable
import collections.abc
import functools
from abc import ABC
import inspect
import json
import types
import typing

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

class InvalidToolArgumentError(ToolError):
    """The agent has provided invalid arguments for the given tool."""

class UserRejectionError(ToolError):
    """The user rejects the proposed action."""


def _format_hint(hint) -> str:
    if hint is inspect.Parameter.empty or hint is typing.Any:
        return "Any"
    if isinstance(hint, type):
        return hint.__name__
    return repr(hint).replace("typing.", "")


def _matches(value, hint) -> bool:
    """Check a value against a type hint, including parameterized generics."""
    if hint is inspect.Parameter.empty or hint is typing.Any:
        return True
    if hint is None or hint is type(None):
        return value is None
    # Unresolved forward references are left permissive.
    if isinstance(hint, str):
        return True

    origin = typing.get_origin(hint)
    args = typing.get_args(hint)

    if origin is typing.Annotated:
        return _matches(value, args[0])
    if origin in (typing.Union, types.UnionType):
        return any(_matches(value, arg) for arg in args)
    if origin is typing.Literal:
        return any(value == arg and type(value) is type(arg) for arg in args)

    if origin in (list, set, frozenset):
        return (
            isinstance(value, origin)
            and (not args or all(_matches(item, args[0]) for item in value))
        )

    if origin is tuple:
        # JSON has no tuple type, so accept lists wherever a tuple is expected.
        if not isinstance(value, (tuple, list)):
            return False
        if not args:
            return True
        if len(args) == 2 and args[1] is Ellipsis:
            return all(_matches(item, args[0]) for item in value)
        return len(value) == len(args) and all(
            _matches(item, arg) for item, arg in zip(value, args)
        )

    if origin is dict:
        if not isinstance(value, dict):
            return False
        if len(args) != 2:
            return True
        key_hint, value_hint = args
        return all(
            _matches(key, key_hint) and _matches(item, value_hint)
            for key, item in value.items()
        )

    if origin in (collections.abc.Sequence, collections.abc.Iterable, collections.abc.Collection):
        return (
            isinstance(value, origin)
            and (not args or all(_matches(item, args[0]) for item in value))
        )

    if origin is collections.abc.Mapping:
        if not isinstance(value, origin):
            return False
        if len(args) != 2:
            return True
        key_hint, value_hint = args
        return all(
            _matches(key, key_hint) and _matches(item, value_hint)
            for key, item in value.items()
        )

    if origin is not None:
        # Callable[...] and similar: validate the runtime origin only.
        return isinstance(origin, type) and isinstance(value, origin)

    if hint is bool:
        return isinstance(value, bool)
    if hint is int:
        return isinstance(value, int) and not isinstance(value, bool)
    if isinstance(hint, type):
        return isinstance(value, hint)

    # Unknown typing construct (TypeVar, ForwardRef, etc.): stay permissive.
    return True


def validate_arguments(func):

    # Inspect once only at decoration time, not every call
    sig = inspect.signature(func)
    try:
        hints = typing.get_type_hints(func, include_extras=True)
    except Exception:
        hints = {}

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            bound = sig.bind(*args, **kwargs)
            bound.apply_defaults()
        except TypeError as e:
            raise InvalidToolArgumentError(f"Invalid arguments: {e}") from e

        for param, arg in bound.arguments.items():
            hint = hints.get(param, sig.parameters[param].annotation)
            if not _matches(arg, hint):
                raise InvalidToolArgumentError(
                    f"Incorrect argument type. Provided for {param}: "
                    f"{type(arg).__name__} ({arg!r}). Expected: {_format_hint(hint)}"
                )

        return func(*args, **kwargs)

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
            return self._normalize(result)
        except ToolError as e:
            return Result.fail(str(e), e.exit_code, e.stdout)
        except Exception as e:
            return Result.fail(f"Tool '{self.name}' crashed: {type(e).__name__}: {e}")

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
