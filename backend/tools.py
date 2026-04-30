"""
All agent tools — implementations, JSON schema definitions, and UI metadata.
"""

import json
import math
import traceback
from datetime import datetime

NOTES: dict[str, str] = {}

# ─────────────────────────────────────────────
# Tool implementations
# ─────────────────────────────────────────────

def calculate(expression: str) -> str:
    try:
        safe = {k: getattr(math, k) for k in dir(math) if not k.startswith("_")}
        safe.update({"abs": abs, "round": round, "pow": pow, "sum": sum})
        result = eval(expression, {"__builtins__": {}}, safe)
        return f"= {result}"
    except Exception as e:
        return f"Error: {e}"

def run_python(code: str) -> str:
    import io, contextlib
    output = io.StringIO()
    try:
        allowed = {"__builtins__": {
            "print": print, "range": range, "len": len, "sum": sum,
            "min": min, "max": max, "sorted": sorted, "list": list,
            "dict": dict, "set": set, "str": str, "int": int,
            "float": float, "bool": bool, "zip": zip, "enumerate": enumerate,
        }}
        with contextlib.redirect_stdout(output):
            exec(code, allowed)
        return output.getvalue() or "(ran successfully, no output)"
    except Exception:
        return f"Error:\n{traceback.format_exc()}"

def search_knowledge(query: str) -> str:
    kb = {
        "machine learning": "ML is a subset of AI where systems learn patterns from data without explicit programming.",
        "neural network": "A neural network is a computing model inspired by the brain, using layers of connected nodes (neurons).",
        "transformer": "The Transformer architecture uses attention mechanisms to process sequences in parallel. Introduced in 'Attention Is All You Need' (2017).",
        "reinforcement learning": "RL trains agents to maximize rewards through trial and error in an environment.",
        "prompt engineering": "The practice of designing inputs to LLMs to elicit desired outputs.",
        "rag": "RAG (Retrieval-Augmented Generation) combines retrieval from a knowledge base with LLM generation.",
        "agent": "An AI agent perceives its environment, uses an LLM to decide actions, executes tools, and loops until a goal is met.",
        "vector database": "A database that stores and searches high-dimensional embedding vectors for semantic similarity.",
        "fine-tuning": "Updating a pre-trained model's weights on a specific dataset to improve task performance.",
        "context window": "The maximum number of tokens an LLM can process in one call (input + output combined).",
        "embeddings": "Dense numerical vector representations of text that capture semantic meaning.",
        "llm": "Large Language Model — a neural network trained on vast text data to understand and generate human language.",
        "openai": "OpenAI is an AI research company known for GPT-4o, ChatGPT, DALL-E, Sora, and Whisper.",
        "langchain": "LangChain is a Python/JS framework for building LLM applications with chains, tools, agents, and memory.",
    }
    query_lower = query.lower()
    matches = []
    for key, val in kb.items():
        if key in query_lower or any(w in query_lower for w in key.split()):
            matches.append(f"**{key.title()}**: {val}")
    return "\n\n".join(matches) if matches else f"No information found for '{query}'."

def get_current_time() -> str:
    now = datetime.utcnow()
    return (f"Date: {now.strftime('%A, %B %d, %Y')}\n"
            f"Time: {now.strftime('%H:%M:%S')} UTC\n"
            f"Week: {now.isocalendar()[1]} of {now.year}")

def take_note(key: str, content: str) -> str:
    NOTES[key] = content
    return f"✓ Saved note '{key}'"

def read_notes(key: str = "") -> str:
    if key:
        return NOTES.get(key, f"No note found for '{key}'")
    if not NOTES:
        return "No notes saved yet."
    return "\n".join(f"• [{k}]: {v}" for k, v in NOTES.items())

def convert_units(value: float, from_unit: str, to_unit: str) -> str:
    table = {
        ("km", "miles"): 0.621371, ("miles", "km"): 1.60934,
        ("kg", "lbs"): 2.20462, ("lbs", "kg"): 0.453592,
        ("meters", "feet"): 3.28084, ("feet", "meters"): 0.3048,
        ("liters", "gallons"): 0.264172, ("gallons", "liters"): 3.78541,
    }
    k = (from_unit.lower(), to_unit.lower())
    if k == ("celsius", "fahrenheit"):
        return f"{value}°C = {value * 9/5 + 32:.2f}°F"
    if k == ("fahrenheit", "celsius"):
        return f"{value}°F = {(value - 32) * 5/9:.2f}°C"
    if k in table:
        return f"{value} {from_unit} = {value * table[k]:.4f} {to_unit}"
    return f"Conversion {from_unit} → {to_unit} not supported."

def clear_notes() -> str:
    NOTES.clear()
    return "All notes cleared."


# ─────────────────────────────────────────────
# Tool dispatch
# ─────────────────────────────────────────────

TOOL_FUNCS = {
    "calculate": calculate,
    "run_python": run_python,
    "search_knowledge": search_knowledge,
    "get_current_time": get_current_time,
    "take_note": take_note,
    "read_notes": read_notes,
    "convert_units": convert_units,
}

def dispatch(name: str, args: dict) -> str:
    if name not in TOOL_FUNCS:
        return f"Unknown tool: {name}"
    try:
        return str(TOOL_FUNCS[name](**args))
    except Exception as e:
        return f"Tool error: {e}"


# ─────────────────────────────────────────────
# JSON Schema definitions (for OpenAI API)
# ─────────────────────────────────────────────

TOOL_DEFINITIONS = [
    {"type": "function", "function": {
        "name": "calculate",
        "description": "Evaluate a math expression. Supports all Python math functions: sqrt, sin, cos, log, pi, e, etc.",
        "parameters": {"type": "object",
                       "properties": {"expression": {"type": "string", "description": "e.g. 'sqrt(144)' or '2**10'"}},
                       "required": ["expression"]}
    }},
    {"type": "function", "function": {
        "name": "run_python",
        "description": "Execute Python code and capture printed output. Use for loops, sequences, or data processing.",
        "parameters": {"type": "object",
                       "properties": {"code": {"type": "string"}},
                       "required": ["code"]}
    }},
    {"type": "function", "function": {
        "name": "search_knowledge",
        "description": "Search a knowledge base about AI, ML, LLMs, and related technologies.",
        "parameters": {"type": "object",
                       "properties": {"query": {"type": "string"}},
                       "required": ["query"]}
    }},
    {"type": "function", "function": {
        "name": "get_current_time",
        "description": "Get the current date and time (UTC).",
        "parameters": {"type": "object", "properties": {}, "required": []}
    }},
    {"type": "function", "function": {
        "name": "take_note",
        "description": "Save an important fact or result to memory for later use in this conversation.",
        "parameters": {"type": "object",
                       "properties": {"key": {"type": "string"}, "content": {"type": "string"}},
                       "required": ["key", "content"]}
    }},
    {"type": "function", "function": {
        "name": "read_notes",
        "description": "Read all saved notes, or look up a specific note by key.",
        "parameters": {"type": "object",
                       "properties": {"key": {"type": "string", "description": "Optional: specific note key"}},
                       "required": []}
    }},
    {"type": "function", "function": {
        "name": "convert_units",
        "description": "Convert between units: km↔miles, kg↔lbs, celsius↔fahrenheit, meters↔feet, liters↔gallons.",
        "parameters": {"type": "object",
                       "properties": {
                           "value": {"type": "number"},
                           "from_unit": {"type": "string"},
                           "to_unit": {"type": "string"}
                       },
                       "required": ["value", "from_unit", "to_unit"]}
    }},
]


# ─────────────────────────────────────────────
# UI metadata (icons, colors for frontend display)
# ─────────────────────────────────────────────

TOOL_META = {
    "calculate":        {"icon": "🧮", "label": "Calculator",      "color": "#4f9ef8"},
    "run_python":       {"icon": "🐍", "label": "Python Runner",   "color": "#f5a623"},
    "search_knowledge": {"icon": "🔍", "label": "Knowledge Base",  "color": "#7ed321"},
    "get_current_time": {"icon": "🕐", "label": "Clock",           "color": "#9b59b6"},
    "take_note":        {"icon": "📝", "label": "Take Note",        "color": "#e67e22"},
    "read_notes":       {"icon": "📖", "label": "Read Notes",       "color": "#1abc9c"},
    "convert_units":    {"icon": "⚖️",  "label": "Unit Converter",  "color": "#e74c3c"},
}
