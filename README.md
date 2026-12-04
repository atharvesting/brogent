# Brogent - An experiment and initial dive into AI agents (without frameworks)

Features implemented:
- Tools (python execution, filesystem)
- Max-step cap
- Error recovery and feedback
- Trace logging

To be implemented:
- Evaluation cases + scoring
- Clearer and stricter orchestration
- Web search tool

---



- The chat API abstracts a lot of features we normally take for granted, such as support for tools, automatic
chat templates based on the model used, and context management. Initially, I wanted to focus on these details by building
them myself before simply using the chat API. Not trying to reinvent the wheel, but making sure that I get what goes on
under the hood. This helped me learn more about:
    - Message formatting and Chat templates
    - Teaching the agent to call tools only using system prompts and structured outputs.



---

See [notebook](notebook/journey.md) for raw notes on experiments

PS - I have already built a simple agent like this [before](https://github.com/atharvesting/mini-projects/tree/main/2026-05_Rudimentary_AI_Agent).
This project focuses on understanding how the model behaves under the harness, what a harness needs to be effective,
and an iterative process of improving overall performance.
