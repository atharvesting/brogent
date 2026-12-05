# TODO.md for NNFS-Extreme (started 00:48 24/07/2026)

### In Progress
- [x] Generate valid Python
  - [x] Dedent `func` with `textwrap.dedent`.
  - [x] Write the module header once (`from brogent.tools.tool_core import Tool, Result` or `ToolError`).
  - [x] Use `repr()` for `name`, `description`, and `arguments` instead of raw interpolation.
  - [x] Require the function name to equal `name`; otherwise `func={name}` is a `NameError`.
  - [ ] Optionally require annotated parameters so validation and prompt metadata stay aligned.

- [x] Use one path
  - [x] `AGENT_MADE_TOOLS_PATH` is currently cwd-relative.
  - [x] Make it module-relative or pass `Brogent.agent_made_tools_path` into `make_tool` so writing and `load_agent_tools` always use the same file.

- [x] Register the new tool live
  - [x] After a successful write, load the file and merge the new `Tool` into `Brogent.tools`.
  - [x] Rebuild the system prompt from the full registry and update `memory.messages[0]["content"]`.
  - [x] Right now `make_tool` only writes; `Brogent` loads tools at startup but never re-syncs after creation.

- [x] Advertise agent-made tools at startup
  - [x] `Brogent.__init__` merges `load_agent_tools(...)` into `self.tools`, but `main.py` builds the system prompt from `TOOL_LIST` only.
  - [x] Rebuild the prompt after loading so the model knows those tools exist.

- [x] Reject duplicates and collisions
  - [x] Reject names already in the registry or already in the generated file.
  - [x] Block overwriting built-ins like `read_file` or `execute_python`.

- [x] Make confirmation injectable
  - [x] `make_tool` still calls `input()` directly. Use the same `confirmation` callback pattern as `execute_python` / `delete_file` so it can be tested and automated.

- [x] Validate before writing / roll back on failure
  - [x] Parse, name-check, and compile the function before touching the file.
  - [x] If the new file can’t be loaded, restore the previous contents instead of leaving a broken module.

- [x] Tests
  - [x] Syntax error in `func`.
  - [x] Function name mismatch.
  - [x] Duplicate name.
  - [x] Rejected confirmation.
  - [x] Successful create → file loads → tool registered → callable.
  - [x] Startup loads an existing agent-made tool and includes it in the prompt.

- [ ] Decide the security model
  - [ ] `load_agent_tools` uses `exec` on agent-written code in-process. That’s arbitrary code execution with full Brogent privileges. For a personal experiment it may be acceptable; for anything untrusted, require review or run in a sandbox.

### Major
- [ ] Evaluation Cases and Grading
- [ ] Tests for list_files
- [ ] Tests for read_file
- [ ] Tests for write_file
- [ ] Tests for edit_file

### Minor


### Documentation


### Backlog
- [ ] Rudimentary Memory Compaction

### Completed ✓
- [x] Add JSONL traces for every conversation.
- [x] Work on the filesystem tool (read, write, create)
- [x] Chat Template Implementation
- [x] Add relative path support in filesystem tool use (2026-11-11)
- [x] File system tool decomposition (Read, Write, Edit, Delete, List Files) (2026-11-13)
