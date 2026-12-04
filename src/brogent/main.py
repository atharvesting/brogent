from brogent.agent import Brogent
from brogent.tools import TOOL_LIST, TOOLS
from brogent.prompts import build_system_prompt
from brogent.client import OllamaClient
from pathlib import Path

if __name__ == "__main__":
    agent_made = "src/brogent/tools/agent_made/test.py"
    client = OllamaClient("qwen3:4b")
    bro = Brogent(client, build_system_prompt(TOOL_LIST), TOOLS, Path(agent_made).resolve().absolute())
    bro.start()
