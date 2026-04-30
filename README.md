# Agents App — Full Stack

A visual AI agent that shows its **live thought process** as it works through your questions.

## What You See

```
┌──────────────────┬───────────────────────────┬────────────────────┐
│   🔧 Tools       │         Chat              │  💭 Thought Trace  │
│                  │                           │                    │
│  🧮 Calculator   │  You: What is sqrt(1764)? │  💭 I need to...   │
│  ● running...    │                           │  🔧 calculate(...)  │
│    sqrt(1764)    │  ━━━━━━━━━━━━━━━━━━━━━━━  │  ✅ = 42           │
│                  │  ✓ 2 steps                │  💭 Now I can...   │
│  🐍 Python       │  Agent: The answer is 42! │                    │
│  ✓ done         │                           │                    │
└──────────────────┴───────────────────────────┴────────────────────┘
```

## Architecture

```
Browser (HTML/CSS/JS)
    │
    │  POST /api/chat  →  SSE stream of events
    ▼
FastAPI Backend (main.py)
    │
    ▼
Agent Loop (agent.py)   ←→   Tools (tools.py)
    │
    ▼
OpenAI gpt-4o-mini
```

## SSE Event Stream

| Event | Payload | Effect |
|-------|---------|--------|
| `TOOL_META` | tool metadata | Build tool cards |
| `THOUGHT` | reasoning text | Show in trace panel |
| `TOOL_CALL` | tool name + args | Highlight tool card |
| `TOOL_RESULT` | result string | Update tool card |
| `TOKEN` | word | Stream final answer |
| `DONE` | step count | Finalize message |
| `ERROR` | message | Show error |

## Quick Start

### 1. Start the backend
```bash
cd agents-app/backend
pip install -r requirements.txt
export OPENAI_API_KEY="sk-..."
python main.py
# → running on http://localhost:8000
```

### 2. Open the frontend
```bash
open agents-app/frontend/index.html
# or serve it:
cd agents-app/frontend
python -m http.server 3000
# → open http://localhost:3000
```

## Tools

| Tool | What it does |
|------|-------------|
| 🧮 Calculator | Eval math expressions (`sqrt`, `sin`, `log`, `pi`, etc.) |
| 🐍 Python Runner | Execute Python code, capture print output |
| 🔍 Knowledge Base | Search AI/ML concepts and definitions |
| 🕐 Clock | Get current date and time |
| 📝 Take Note | Save facts to memory |
| 📖 Read Notes | Recall saved notes |
| ⚖️ Unit Converter | km↔miles, kg↔lbs, celsius↔fahrenheit, etc. |

## Try These

- "What is the 15th Fibonacci number? Is it prime?"
- "What is RAG? If I process 500 queries/day at $0.002 each, what's my monthly cost?"
- "Write Python code to find the first 10 perfect numbers. Run it."
- "Save 'favorite_model' = 'gpt-4o'. Read it back. What time is it?"
- "I weigh 75kg. Convert to lbs. If I lose 1 lb/week, how many weeks to reach 150 lbs?"
