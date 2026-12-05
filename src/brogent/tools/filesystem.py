from pathlib import Path
from brogent.tools.tool_core import Tool, ToolError, user_prompt
import tempfile
import os
import shutil
from functools import partial
from typing import Callable

ROOT_PATH = "/home/yolomofo/Desktop/Main/code/brogent/"

def _validate_and_resolve_path(root: Path, path_str: str) -> Path:
    target_path = Path(path_str)
    root = root.resolve(strict=True)

    if not target_path.is_absolute():
        target_path = root / target_path

    resolved_path = target_path.resolve()

    try:
        resolved_path.relative_to(root)
        return resolved_path
    except ValueError:
        raise PermissionError(f"{resolved_path} is outside allowed folder ({root}.)")

def _list_files(root: Path, directory_path: str) -> str:
    try:
        resolved_path = _validate_and_resolve_path(root, directory_path)
        if resolved_path.is_file():
            raise ToolError(f"{resolved_path} points to a file path. Make sure to use a directory path.")

        resolved_path.resolve(strict=True)
        files = "\n".join([f.name for f in resolved_path.iterdir() if f.is_file()])
        return f"Files inside {resolved_path.name}:\n{files}"

    except ToolError:
        raise
    except Exception as e:
        raise ToolError(f"Error: List operation failed. Check arguments. {e}") from e


def _read_file(root: Path, file_path: str) -> str:
    try:
        resolved_path = _validate_and_resolve_path(root, file_path)
        return Path.read_text(resolved_path)

    except Exception as e:
        raise ToolError(f"Error: Couldn't read file. {e}") from e


def _write_file(root: Path, file_path: str, content: str) -> str:
    try:
        resolved_path = _validate_and_resolve_path(root, file_path)

        if Path.exists(resolved_path):
            raise ToolError("Error: Path already exists. Cannot overwrite file. If applicable, use the edit tool instead.")

        resolved_path.parent.mkdir(parents=True, exist_ok=True)

        with open(resolved_path, "w", encoding="utf-8") as f:
            f.write(content)

        return f"File {resolved_path} Written Successfully"

    except ToolError:
        raise
    except Exception as e:
        raise ToolError(f"Error: Couldn't write file. {e}") from e


def _delete_file(root: Path, file_path: str, reason: str, confirmation: Callable[[], None] | None = None) -> str:

    try:
        resolved_path = _validate_and_resolve_path(root, file_path)
        if confirmation is None:
            confirmation = partial(
                user_prompt,
                f"Agent wants to delete file '{file_path}'.\nReason stated: {reason}",
                "File deletion request rejected.",
            )
        confirmation()
        resolved_path.unlink()
        return f"File {resolved_path} successfully deleted."

    except ToolError:
        raise
    except Exception as e:
        raise ToolError(f"Error: Couldn't delete file. {e}") from e


def _edit_file(root: Path,
               file_path: str,
               old_string: str,
               new_string: str,
               replace_all: bool = False) -> str:

    try:
        file = _validate_and_resolve_path(root, file_path)

        if not file.exists():
            raise ToolError(f"{file_path} does not exist.")
        if not file.is_file():
            raise ToolError(f"{file_path} is not a regular file.")

        text = Path.read_text(file)
        count = text.count(old_string)

        if count == 0:
            raise ToolError(
                f"Could not find old_string in {file_path}. "
                "Copy the exact text from read_file, including spaces and indentation."
            )

        if count > 1 and not replace_all:
            raise ToolError(
                f"old_string appears {count} times in {file_path}. "
                "Either include more surrounding lines so it is unique, "
                "or pass replace_all=True to change every copy."
            )

        updated = text.replace(old_string, new_string, -1 if replace_all else 1)

        tmp_name = None
        try:
            fd, tmp_name = tempfile.mkstemp(dir=file.parent, prefix=f".{file.name}.", suffix=".tmp")

            with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
                fh.write(updated)
                fh.flush()
                os.fsync(fh.fileno())

            shutil.copymode(file, tmp_name)
            os.replace(tmp_name, file)
        finally:
            if tmp_name is not None:
                Path(tmp_name).unlink(missing_ok=True)

        return f"{file} edited successfully."

    except ToolError:
        raise
    except PermissionError as e:
        raise ToolError(str(e)) from e
    except FileNotFoundError:
        raise ToolError(f"{file_path} does not exist.") from None
    except Exception as e:
        raise ToolError(f"Error: Couldn't edit file. {e}") from e

def build_filesystem_tools(root: str) -> dict[str, Tool]:
    root = Path(root).resolve()
    return {
        "list_files": Tool(
            name="list_files",
            description="List files in an existing directory",
            func=partial(_list_files, root=root),
            arguments=[
                ("directory_path", "str")
            ]
        ),
        "read_file": Tool(
            name="read_file",
            description="Read the contents of a text file",
            func=partial(_read_file, root=root),
            arguments=[
                ("file_path", "str")
            ]
        ),
        "write_file": Tool(
            name="write_file",
            description="Write content to a new file. Fails if the file already exists",
            func=partial(_write_file, root=root),
            arguments=[
                ("file_path", "str"),
                ("content", "str")
            ]
        ),
        "delete_file": Tool(
            name="delete_file",
            description="Delete a file. Requires a reason for the deletion",
            func=partial(_delete_file, root=root),
            arguments=[
                ("file_path", "str"),
                ("reason", "str")
            ]
        ),
        "edit_file": Tool(
            name="edit_file",
            description="Edit a file. Append, Update, or Delete lines",
            func=partial(_edit_file, root=root),
            arguments=[
                ("file_path", "str"),
                ("old_string", "str"),
                ("new_string", "str"),
                ("replace_all", "bool")
            ]
        )
    }

FILESYSTEM_TOOLS = build_filesystem_tools(ROOT_PATH)
