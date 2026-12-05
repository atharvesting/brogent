from brogent.client import OllamaClient, Response
from brogent.tools.make_tool import AGENT_MADE_TOOLS_PATH, build_make_tool, load_agent_tools
from brogent.prompts import build_system_prompt
from pydantic import ValidationError
import json
import pathlib
from datetime import datetime
from pathlib import Path

MAX_STEPS = 10

class Memory:
    def __init__(self, system: str):
        self.messages = [{"role": "system", "content": system}]
        timestamp = datetime.now().strftime("%Y-%m-%d-%Hh%Mm")
        chat_id = f"bro-{timestamp}.json"
        self.trace_path = pathlib.Path("traces") / chat_id
        self.trace_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.trace_path, "w") as t:
            json.dump(self.messages, t, indent=4)

    def _get_messages(self):
            messages = ""
            for mesdic in self.messages:
                messages += mesdic["role"] + ": " + str(mesdic["content"]) + "\n"

            return messages

    def _append(self, role: str, content: str) -> None:
        self.messages.append({"role": role, "content": content})
        self._update()

    def _update(self):
        with open(self.trace_path, "w") as t:
            t.write(json.dumps(self.messages, indent=4))

class Brogent:
    def __init__(self, api: OllamaClient, system: str, tools: dict, agent_made_tools_path: Path | None):
        self.api = api
        self.system = system
        self.memory = Memory(system)
        self.tools = dict(tools)
        if agent_made_tools_path is not None:
            self.tools.update(load_agent_tools(agent_made_tools_path))

        self.tools["make_tool"] = build_make_tool(
            self.tools,
            agent_made_tools_path or AGENT_MADE_TOOLS_PATH,
            on_register=self._refresh_system_prompt,
        )
        self._refresh_system_prompt()

    def _refresh_system_prompt(self) -> None:
        self.system = build_system_prompt(list(self.tools.values()))
        self.memory.messages[0]["content"] = self.system
        self.memory._update()

    def chat(self, message: str) -> None:

        self.memory._append("user", message)

        for _ in range(MAX_STEPS):
            full_response = self.api.chat(self.memory.messages)

            if full_response is None:
                print("Exception: No response from the model. Try asking again!")
                return

            raw = full_response.message.content
            response = self.parse_response(raw)

            if not response:
                print("Exception: Structured output failure. Try asking again!")
                return

            response.thought = full_response.message.thinking or ""

            self.memory._append("assistant", response.model_dump_json())

            if response.kind == "final":
                return response.answer

            if response.tool is None:
                self.memory._append("tool", "Error: kind='tool' but no tool call was provided. Reply with kind='final'.")
                continue

            if response.tool.tool_name in self.tools:
                try:
                    result = self.tools[response.tool.tool_name](**response.tool.tool_arguments)
                except Exception as e:
                    result = {
                        "success": False,
                        "stdout": "",
                        "stderr": f"Error: Tool call failed. {e}",
                        "exit_code": 1
                    }
                self.memory._append("tool", json.dumps(result))
            else:
                self.memory._append("tool", f"The tool {response.tool.tool_name} does not exist")

        print(f"[stopped: hit MAX_STEPS={MAX_STEPS} without a final answer]")

    def parse_response(self, response: str) -> Response | None:
        try:
            validated = Response.model_validate_json(response)
            return validated

        except ValidationError as e:
            print("Model response did not conform to predefined structure.")
            print("Cannot reliably proceed with the task.")
            return None

    def start(self):
        while True:
            print()
            user = input("User > ")
            if user in ("quit", "exit"):
                break
            result = self.chat(user)
            print("\nBrogent ==>", result)

        print("\nBrogent Session concluded.")




