import pytest

from brogent.agent import Brogent
from brogent.prompts import build_system_prompt
from brogent.tools import TOOLS
from brogent.tools.make_tool import build_make_tool
from brogent.tools.tool_core import InvalidToolArgumentError, ToolError


def _tool(tools, path, refresh=None):
    return build_make_tool(tools, path, on_register=refresh)


def test_make_tool_writes_loads_registers_and_refreshes(tmp_path):
    path = tmp_path / "agent_tools.py"
    registry = {}
    refreshed = []

    make_tool = _tool(registry, path, lambda: refreshed.append(True))
    result = make_tool.func(
        name="add",
        description="Add two numbers",
        func="def add(a: int, b: int) -> int:\n    return a + b",
        arguments=[["a", "int"], ["b", "int"]],
        confirmation=lambda: None,
    )

    assert result == 'Tool "add" created successfully'
    assert list(registry) == ["add"]
    assert registry["add"](a=2, b=3)["stdout"] == "5"
    assert refreshed == [True]
    assert "def add" in path.read_text(encoding="utf-8")


def test_make_tool_appends_to_existing_file(tmp_path):
    path = tmp_path / "agent_tools.py"
    registry = {}
    make_tool = _tool(registry, path)

    for name in ("one", "two"):
        make_tool.func(
            name=name,
            description=name,
            func=f"def {name}():\n    return {name!r}",
            arguments=[],
            confirmation=lambda: None,
        )

    assert list(registry) == ["one", "two"]
    assert path.read_text(encoding="utf-8").count("from brogent.tools.tool_core import Tool") == 1


def test_make_tool_rejects_duplicate_name(tmp_path):
    path = tmp_path / "agent_tools.py"
    registry = {"add": object()}
    make_tool = _tool(registry, path)

    with pytest.raises(InvalidToolArgumentError):
        make_tool.func(
            name="add",
            description="dup",
            func="def add():\n    return 1",
            arguments=[],
            confirmation=lambda: None,
        )


def test_make_tool_rejects_name_mismatch(tmp_path):
    path = tmp_path / "agent_tools.py"
    make_tool = _tool({}, path)

    with pytest.raises(InvalidToolArgumentError):
        make_tool.func(
            name="add",
            description="bad",
            func="def other():\n    return 1",
            arguments=[],
            confirmation=lambda: None,
        )


def test_make_tool_rejects_syntax_error(tmp_path):
    path = tmp_path / "agent_tools.py"
    make_tool = _tool({}, path)

    with pytest.raises(ToolError):
        make_tool.func(
            name="add",
            description="bad",
            func="def add(:\n    return 1",
            arguments=[],
            confirmation=lambda: None,
        )


def test_make_tool_propagates_rejection(tmp_path):
    path = tmp_path / "agent_tools.py"
    registry = {}
    make_tool = _tool(registry, path)

    def reject():
        raise ToolError("nope")

    with pytest.raises(ToolError):
        make_tool.func(
            name="add",
            description="bad",
            func="def add():\n    return 1",
            arguments=[],
            confirmation=reject,
        )

    assert registry == {}
    assert not path.exists()


def test_brogent_loads_agent_tools_and_refreshes_prompt(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "agent_tools.py"
    path.write_text(
        "from brogent.tools.tool_core import Tool\n\n"
        "def hello():\n    return 'hi'\n\n"
        "hello = Tool(name='hello', description='Say hi', func=hello, arguments=[])\n",
        encoding="utf-8",
    )

    bro = Brogent(object(), build_system_prompt(list(TOOLS.values())), TOOLS, path)

    assert "hello" in bro.tools
    assert "make_tool" in bro.tools
    assert "hello" in bro.memory.messages[0]["content"]
    assert "make_tool" in bro.memory.messages[0]["content"]
    assert bro.tools["hello"]()["stdout"] == "hi"
