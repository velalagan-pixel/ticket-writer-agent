"""OpenAI-compatible HTTP endpoint for the ticket writer, so a simulator can talk to it.

    uvicorn server:api --port 8080
    POST /v1/chat/completions  {"messages": [{"role": "user", "content": "..."}]}
"""

import time
import uuid

from fastapi import FastAPI
from langchain_core.messages import AIMessage, HumanMessage
from pydantic import BaseModel

from graph import MODEL, app, reply_text

api = FastAPI(title="Ticket writer")


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[Message]
    model: str | None = None


@api.get("/health")
def health() -> dict:
    return {"ok": True}


@api.post("/v1/chat/completions")
def chat(req: ChatRequest) -> dict:
    history = [
        HumanMessage(m.content) if m.role == "user" else AIMessage(m.content)
        for m in req.messages
        if m.role in ("user", "assistant")
    ]
    result = app.invoke({"messages": history}, {"recursion_limit": 30})
    return {
        "id": f"chatcmpl-{uuid.uuid4().hex[:12]}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": MODEL,
        "choices": [
            {"index": 0, "message": {"role": "assistant", "content": reply_text(result["messages"][-1])}, "finish_reason": "stop"}
        ],
    }
