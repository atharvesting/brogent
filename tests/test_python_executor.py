from brogent.tools.python_executor import execute_python
from brogent.tools.tool_core import UserRejectionError


def test_successful_code_returns_success():
    res = execute_python(code="print('hello')", confirmation=lambda: None)
    assert res["success"] is True
    assert res["stdout"] == "hello\n"
    assert res["exit_code"] == 0


def test_failing_code_returns_failure():
    res = execute_python(code="print(1 / 0)", confirmation=lambda: None)
    assert res["success"] is False
    assert res["stdout"] == ""
    assert "ZeroDivisionError" in res["stderr"]
    assert res["exit_code"] != 0


def test_failing_code_preserves_partial_stdout():
    res = execute_python(code="print('before'); 1 / 0", confirmation=lambda: None)
    assert res["success"] is False
    assert res["stdout"] == "before\n"
    assert "ZeroDivisionError" in res["stderr"]
    assert res["exit_code"] != 0


def test_syntax_error_returns_failure():
    res = execute_python(code="print('Hello world!'", confirmation=lambda: None)
    assert res["success"] is False
    assert res["stdout"] == ""
    assert "SyntaxError" in res["stderr"]
    assert res["exit_code"] != 0


def test_timeout_returns_failure():
    res = execute_python(
        code="import time; time.sleep(5)",
        timeout_seconds=1,
        confirmation=lambda: None,
    )
    assert res["success"] is False
    assert res["stdout"] == ""
    assert "timed out" in res["stderr"]
    assert res["exit_code"] == -1


def test_result_has_expected_shape():
    res = execute_python(code="print('Hello world!')", confirmation=lambda: None)
    assert res["success"] is True
    assert "success" in res
    assert "stdout" in res
    assert "stderr" in res
    assert "exit_code" in res
    assert isinstance(res["success"], bool)
    assert isinstance(res["stdout"], str)
    assert isinstance(res["stderr"], str)
    assert isinstance(res["exit_code"], int)


def test_invalid_code_type_returns_failure():
    res = execute_python(code=123, confirmation=lambda: None)
    assert res["success"] is False
    assert "Incorrect argument type" in res["stderr"]
    assert res["exit_code"] != 0


def test_user_rejection_returns_failure():
    def reject():
        raise UserRejectionError("Code execution rejected. Do not run this again.")

    res = execute_python(code="print('hello')", confirmation=reject)
    assert res["success"] is False
    assert "rejected" in res["stderr"]
    assert res["stdout"] == ""
