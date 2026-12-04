from .filesystem import FILESYSTEM_TOOLS
from .python_executor import execute_python
from .make_tool import make_tool

TOOLS = FILESYSTEM_TOOLS | {"execute_python": execute_python} | {"make_tool": make_tool}
TOOL_LIST = list(FILESYSTEM_TOOLS.values()) + [execute_python] + [make_tool]
