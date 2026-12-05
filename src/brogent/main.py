from brogent.agent import Brogent
from brogent.tools import TOOLS
from brogent.tools.make_tool import AGENT_MADE_TOOLS_PATH
from brogent.prompts import build_system_prompt
from brogent.client import OllamaClient

if __name__ == "__main__":
    client = OllamaClient("qwen3:4b")
    bro = Brogent(client, build_system_prompt(list(TOOLS.values())), TOOLS, AGENT_MADE_TOOLS_PATH)
    bro.start()
