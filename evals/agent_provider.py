from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from dotenv import load_dotenv

load_dotenv(REPO_ROOT / ".env")
os.environ.setdefault(
    "LANGFUSE_BASE_URL",
    os.getenv("LANGFUSE_NEXTAUTH_URL", "http://127.0.0.1:3000"),
)

from src.app.agent import DEFAULT_MAX_STEPS, DEFAULT_MODEL, run_agent


def call_api(
    prompt: str,
    options: dict[str, Any],
    context: dict[str, Any],
) -> dict[str, Any]:
    config = (options or {}).get("config") or {}
    model = str(config.get("model", DEFAULT_MODEL))
    max_steps = int(config.get("max_steps", DEFAULT_MAX_STEPS))
    session_id = str(config.get("session_id", "fase5-eval"))
    user_id = str(config.get("user_id", "promptfoo-eval"))

    result = run_agent(
        question=prompt,
        model=model,
        max_steps=max_steps,
        session_id=session_id,
        user_id=user_id,
    )
    return {"output": result.model_dump_json(ensure_ascii=False)}
