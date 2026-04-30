"""
FastAPI backend for the Agents App.

Endpoints:
  GET  /api/tools          — list all available tools with metadata
  POST /api/chat           — run agent, stream SSE events
  POST /api/clear          — clear conversation history + notes
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from agent import run_agent_stream, clear_history
from tools import TOOL_META, TOOL_DEFINITIONS, clear_notes

app = FastAPI(title="Agents App")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str


@app.get("/api/tools")
def get_tools():
    return {
        "tools": [
            {
                "name": t["function"]["name"],
                "description": t["function"]["description"],
                **TOOL_META.get(t["function"]["name"], {}),
            }
            for t in TOOL_DEFINITIONS
        ]
    }


@app.post("/api/chat")
def chat(req: ChatRequest):
    return StreamingResponse(
        run_agent_stream(req.message),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/api/clear")
def clear():
    clear_history()
    clear_notes()
    return {"status": "cleared"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
