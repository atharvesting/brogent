from typing import TypedDict, Callable
import functools
from abc import ABC
import inspect
import typing

class ToolResult(TypedDict):
    success: bool
    stdout: str
    stderr: str
    exit_code: int

def validate_arguments(func):

    # Inspect once only at decoration time, not every call
    sig = inspect.signature(func)

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            bound = sig.bind(*args, **kwargs)
            bound.apply_defaults()
        except TypeError:
            return Result.fail()

        for param, arg in bound.arguments.items():
            expected_type =  sig.parameters[param].annotation
            if expected_type is inspect.Parameter.empty or expected_type is typing.Any:
                continue
            if not isinstance(arg, expected_type):
                return Result.fail(f"Incorrect argument type. Provided for {param}: {type(arg)}. Expected: {expected_type}")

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

    def __call__(self, **kwargs) -> ToolResult:
        result = self.func(**kwargs)
        
        """
        - Each function should simply return its result.
        - The function is wrapped by a validator that checks for argument type validity by checking against type hints.
        - The return value of the function is wrapped by __call__() which parses it and returns a ToolResult.
        """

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

    def fail(stderr: str, exit_code: int = 1) -> ToolResult:
        return {
            "success": False,
            "stdout": "",
            "stderr": stderr,
            "exit_code": exit_code
        }

