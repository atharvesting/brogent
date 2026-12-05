from brogent.tools.tool_core import Tool, ToolError


def _double(x: int):
    return x * 2


def _join(items: list[str]):
    return ",".join(items)


def _fails():
    raise ToolError("boom", stdout="partial", exit_code=7)


double = Tool("double", "Double a number", _double, [("x", "int")])
join = Tool("join", "Join strings", _join, [("items", "list[str]")])
fails = Tool("fails", "Always fails", _fails, [])


def test_plain_return_is_normalized_to_success():
    res = double(x=3)
    assert res == {
        "success": True,
        "stdout": "6",
        "stderr": "",
        "exit_code": 0,
    }


def test_generic_annotations_are_skipped_by_the_validator():
    res = join(items=["a", "b"])
    assert res["success"] is True
    assert res["stdout"] == "a,b"


def test_tool_error_carries_stdout_and_exit_code():
    res = fails()
    assert res == {
        "success": False,
        "stdout": "partial",
        "stderr": "boom",
        "exit_code": 7,
    }


def test_invalid_argument_type_returns_failure():
    res = double(x="3")
    assert res["success"] is False
    assert "Incorrect argument type" in res["stderr"]
