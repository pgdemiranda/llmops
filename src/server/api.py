from __future__ import annotations

import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import BaseModel, Field

from src.app.agent import (
    DEFAULT_MAX_STEPS,
    DEFAULT_MODEL,
    AgentResponse,
    run_agent,
)
from src.ingestion.index_docs import configure_logging

load_dotenv()
os.environ.setdefault(
    "LANGFUSE_BASE_URL",
    os.getenv("LANGFUSE_NEXTAUTH_URL", "http://127.0.0.1:3000"),
)
configure_logging()

LOGGER = logging.getLogger("llmops.api")

app = FastAPI(
    title="LLMOps Agent API",
    version="0.1.0",
)


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1500)
    model: str = Field(default=DEFAULT_MODEL, min_length=2, max_length=100)
    max_steps: int = Field(default=DEFAULT_MAX_STEPS, ge=1, le=6)
    session_id: str = Field(default="fase4-api", min_length=1, max_length=120)
    user_id: str = Field(default="pablo-lab", min_length=1, max_length=120)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "llmops-agent-api"}


@app.post("/chat", response_model=AgentResponse)
def chat(request: ChatRequest) -> AgentResponse:
    LOGGER.info(
        "POST /chat session_id=%s user_id=%s model=%s",
        request.session_id,
        request.user_id,
        request.model,
    )
    return run_agent(
        question=request.question,
        model=request.model,
        max_steps=request.max_steps,
        session_id=request.session_id,
        user_id=request.user_id,
    )
