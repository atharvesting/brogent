# Brogent - An experiment and initial dive into AI agents (without frameworks)

Brogent is a small, framework-free agent built on Ollama. It uses structured JSON for tool calls and final answers, logs every conversation, and can write, load, and register new Python tools while it runs.

Features implemented:
- Built-in tools:
  - Filesystem: `list_files`, `read_file`, `write_file`, `edit_file`, `delete_file` (sandboxed root, string paths, confirmation before delete)
  - `execute_python` (confirmation, timeout, output capture)
  - `make_tool` (validates agent-written source, persists it, and registers it live)
- Plain-value tool contract: functions return normal values and raise `ToolError` on expected failure; `Tool.__call__` wraps results as `{success, stdout, stderr, exit_code}`
- Runtime argument validation from type hints, including containers, `Union`/`Optional`, `Literal`, `Annotated`, and sequence/mapping generics
- Persisted agent-made tools, loaded at startup and advertised in the system prompt immediately after creation
- Max-step cap, error recovery and feedback
- JSON trace logging under `traces/`
- Injectable confirmation callbacks for destructive actions
- Clearer and stricter orchestration

To be implemented:
- Evaluation cases + scoring
- Rudimentary memory compaction
- More reliable tool selection (actionable unknown-tool errors, stricter schema/prompt guidance, repeated-call guard)
- A security model for agent-written code (`exec` currently runs it in-process)

## Running

Requires Python 3.12+, [uv](https://docs.astral.sh/uv/), a local Ollama server, and the model configured in `src/brogent/main.py` (`qwen3:4b` by default).

```bash
uv sync
uv run python -m brogent.main
```

## Tests

```bash
uv run pytest
```

61 tests cover the tool contract, filesystem tools, Python executor, complex type hints, and the full `make_tool` lifecycle.

## Project layout

- `src/brogent/client.py` - Ollama client and structured `Response` schema
- `src/brogent/agent.py` - memory, main loop, tool dispatch, prompt refresh
- `src/brogent/tools/tool_core.py` - `Tool`, argument validation, `ToolError`, `Result`
- `src/brogent/tools/` - filesystem, Python executor, and `make_tool`
- `src/brogent/tools/agent_made/test.py` - persisted agent-created tools
- `tests/` - pytest suite
- `traces/` - saved conversations

---

The chat API abstracts a lot of features we normally take for granted, such as support for tools, automatic
chat templates based on the model used, and context management. Initially, I wanted to focus on these details by building
them myself before simply using the chat API. Not trying to reinvent the wheel, but making sure that I get what goes on
under the hood. This helped me learn more about:
- Message formatting and chat templates
- Teaching the agent to call tools only using system prompts and structured outputs

See [notebook](notebook/journey.md) for raw notes on experiments.
