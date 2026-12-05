from typing import Annotated, Literal

from brogent.tools.tool_core import Tool, ToolError


def _double(x: int):
    return x * 2


def _add(a: int, b: int = 1):
    return a + b


def _join(items: list[str]):
    return ",".join(items)


def _pairs(items: list[tuple[str, str]]):
    return ",".join(f"{key}={value}" for key, value in items)


def _counts(values: dict[str, int]):
    return str(sum(values.values()))


def _maybe(text: str | None = None):
    return text or "none"


def _annotated(x: Annotated[int, "positive"]):
    return x


def _mode(mode: Literal["fast", "slow"]):
    return mode


def _circular():
    data = {}
    data["self"] = data
    return data


def _fails():
    raise ToolError("boom", stdout="partial", exit_code=7)


double = Tool("double", "Double a number", _double, [("x", "int")])
add = Tool("add", "Add two numbers", _add, [("a", "int"), ("b", "int")])
join = Tool("join", "Join strings", _join, [("items", "list[str]")])
pairs = Tool("pairs", "Join pairs", _pairs, [("items", "list[tuple[str, str]]")])
counts = Tool("counts", "Sum a mapping", _counts, [("values", "dict[str, int]")])
maybe = Tool("maybe", "Return text or none", _maybe, [("text", "str | None")])
annotated = Tool("annotated", "Annotated int", _annotated, [("x", "int")])
mode = Tool("mode", "Pick a mode", _mode, [("mode", "Literal['fast', 'slow']")])
circular = Tool("circular", "Return a circular structure", _circular, [])
fails = Tool("fails", "Always fails", _fails, [])


def test_plain_return_is_normalized_to_success():
    res = double(x=3)
    assert res == {
        "success": True,
        "stdout": "6",
        "stderr": "",
        "exit_code": 0,
    }


def test_list_annotation_accepts_lists_and_validates_items():
    res = join(items=["a", "b"])
    assert res["success"] is True
    assert res["stdout"] == "a,b"

    res = join(items=["a", 1])
    assert res["success"] is False
    assert "Incorrect argument type" in res["stderr"]


def test_list_of_tuples_accepts_json_lists():
    res = pairs(items=[["a", "1"], ["b", "2"]])
    assert res["success"] is True
    assert res["stdout"] == "a=1,b=2"


def test_dict_annotation_validates_keys_and_values():
    res = counts(values={"a": 1, "b": 2})
    assert res["success"] is True
    assert res["stdout"] == "3"

    res = counts(values={"a": "1"})
    assert res["success"] is False
    assert "Incorrect argument type" in res["stderr"]


def test_optional_annotation_accepts_none_and_values():
    assert maybe()["success"] is True
    assert maybe(text=None)["success"] is True
    assert maybe(text="hi")["success"] is True

    res = maybe(text=1)
    assert res["success"] is False
    assert "Incorrect argument type" in res["stderr"]


def test_annotated_and_literal_hints_are_enforced():
    assert annotated(x=1)["success"] is True
    assert annotated(x="1")["success"] is False

    assert mode(mode="fast")["success"] is True
    assert mode(mode="other")["success"] is False


def test_missing_argument_returns_invalid_arguments():
    res = add()
    assert res["success"] is False
    assert "Invalid arguments" in res["stderr"]
    assert "crashed" not in res["stderr"]


def test_unexpected_argument_returns_invalid_arguments():
    res = add(a=1, c=2)
    assert res["success"] is False
    assert "Invalid arguments" in res["stderr"]
    assert "crashed" not in res["stderr"]


def test_normalization_errors_are_caught():
    res = circular()
    assert res["success"] is False
    assert "crashed" in res["stderr"]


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
