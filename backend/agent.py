"""
Agent loop — streams events to the frontend via SSE.

Event types:
  THOUGHT    — the agent's reasoning text (from assistant message content)
  TOOL_CALL  — agent is about to use a tool
  TOOL_RESULT — result returned from a tool
  TOKEN      — a token of the final answer
  DONE       — stream complete
  ERROR      — something went wrong
"""

import json
import os
from typing import Generator
from openai import OpenAI

from tools import TOOL_DEFINITIONS, TOOL_META, dispatch

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

SYSTEM = """You are a capable, thoughtful AI agent with access to several tools.

For each task:
1. Think step by step about what you need to find out
2. Use the most appropriate tool for each sub-problem  
3. Use take_note to save important intermediate results
4. Give a clear, complete final answer

Always explain your reasoning and cite specific results from your tools."""

MAX_STEPS = 15

conversation_history: list[dict] = []


def sse(event: str, data: dict) -> str:
    return f"data: {json.dumps({'event': event, **data})}\n\n"


def run_agent_stream(user_message: str) -> Generator[str, None, None]:
    global conversation_history

    messages = [
        {"role": "system", "content": SYSTEM},
        *conversation_history[-8:],
        {"role": "user", "content": user_message},
    ]

    # Emit tool metadata once so frontend can build the tool panel
    yield sse("TOOL_META", {"tools": TOOL_META})

    for step in range(MAX_STEPS):
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                tools=TOOL_DEFINITIONS,
            )
        except Exception as e:
            yield sse("ERROR", {"message": str(e)})
            return

        msg = response.choices[0].message
        messages.append(msg)

        # Emit any reasoning text (assistant's thinking)
        if msg.content:
            yield sse("THOUGHT", {"text": msg.content})

        # Final answer
        if response.choices[0].finish_reason == "stop":
            # Stream the final answer token by token
            for word in (msg.content or "").split(" "):
                yield sse("TOKEN", {"text": word + " "})
            yield sse("DONE", {"steps": step + 1})

            conversation_history.append({"role": "user", "content": user_message})
            conversation_history.append({"role": "assistant", "content": msg.content})
            return

        # Tool calls
        for tool_call in msg.tool_calls:
            name = tool_call.function.name
            args = json.loads(tool_call.function.arguments)

            yield sse("TOOL_CALL", {
                "tool": name,
                "args": args,
                "meta": TOOL_META.get(name, {"icon": "🔧", "label": name, "color": "#888"}),
            })

            result = dispatch(name, args)

            yield sse("TOOL_RESULT", {
                "tool": name,
                "result": result[:800],  # truncate very long results
            })

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result,
            })

    yield sse("DONE", {"steps": MAX_STEPS, "warning": "Max steps reached"})


def clear_history():
    global conversation_history
    conversation_history.clear()
