from __future__ import annotations

import argparse
import logging
import os
from typing import Any

from dotenv import load_dotenv
from langfuse import get_client, propagate_attributes
from openai import OpenAI

LOGGER = logging.getLogger("llmops.fase2_prompts")

DEFAULT_FALLBACK_PROMPT: list[dict[str, str]] = [
    {
        "role": "system",
        "content": (
            "Voce e um engenheiro de IA objetivo. "
            "Responda em portugues de forma concisa, sem emojis."
        ),
    },
    {
        "role": "user",
        "content": "Explique {{conceito}} no contexto de {{contexto}}.",
    },
]


def configure_logging() -> None:
    level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        level=getattr(logging, level_name, logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    )


def run_managed_prompt(
    prompt_name: str,
    label: str,
    conceito: str,
    contexto: str,
    session_id: str,
    user_id: str,
) -> str:
    litellm_base_url = os.getenv("LITELLM_BASE_URL", "http://127.0.0.1:4000/v1")
    litellm_api_key = os.getenv("LITELLM_VIRTUAL_KEY", "")
    if not litellm_api_key:
        raise RuntimeError(
            "Variavel LITELLM_VIRTUAL_KEY nao definida no ambiente/.env."
        )

    langfuse = get_client()
    prompt = langfuse.get_prompt(
        prompt_name,
        label=label,
        type="chat",
        cache_ttl_seconds=0,
        fallback=DEFAULT_FALLBACK_PROMPT,
    )
    config: dict[str, Any] = prompt.config or {}
    model = str(config.get("model", "chat-primary"))
    temperature = float(config.get("temperature", 0.2))
    max_tokens = int(config.get("max_tokens", 180))

    messages = prompt.compile(conceito=conceito, contexto=contexto)
    tags = [
        "fase-2",
        "prompt-management",
        f"prompt:{prompt.name}",
        f"label:{label}",
        f"v{prompt.version}",
    ]
    trace_name = f"prompt-{prompt.name}-{label}-v{prompt.version}"

    client = OpenAI(base_url=litellm_base_url, api_key=litellm_api_key)

    try:
        with propagate_attributes(
            user_id=user_id,
            session_id=session_id,
            tags=tags,
            trace_name=trace_name,
        ):
            with langfuse.start_as_current_observation(
                name=trace_name,
                as_type="generation",
                model=model,
                model_parameters={
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                },
                input=messages,
                prompt=prompt,
                metadata={"label": label, "prompt_version": prompt.version},
            ) as generation:
                response = client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    extra_body={
                        "metadata": {
                            "session_id": session_id,
                            "trace_user_id": user_id,
                            "trace_name": f"gateway-{trace_name}",
                            "tags": tags,
                        }
                    },
                )
                content = response.choices[0].message.content or ""
                usage = response.usage
                usage_details = (
                    {
                        "input": usage.prompt_tokens,
                        "output": usage.completion_tokens,
                        "total": usage.total_tokens,
                    }
                    if usage is not None
                    else None
                )
                generation.update(
                    output={"role": "assistant", "content": content},
                    usage_details=usage_details,
                )
    finally:
        langfuse.flush()

    LOGGER.info(
        "prompt=%s label=%s version=%s model=%s response=%s",
        prompt.name,
        label,
        prompt.version,
        model,
        content,
    )
    return content


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Executa um prompt versionado do Langfuse v4 via LiteLLM Proxy."
    )
    parser.add_argument(
        "--prompt", default="assistant-explainer", help="Nome do prompt no Langfuse."
    )
    parser.add_argument(
        "--label", default="production", help="Label do prompt (ex.: production, staging)."
    )
    parser.add_argument(
        "--conceito", default="Error Analysis", help="Variavel {{conceito}}."
    )
    parser.add_argument(
        "--contexto", default="LLMOps com Langfuse v4", help="Variavel {{contexto}}."
    )
    parser.add_argument(
        "--session-id", default="fase2-prompts-01", help="Session ID para agrupar traces."
    )
    parser.add_argument(
        "--user-id", default="pablo-lab", help="User ID associado ao trace."
    )
    return parser.parse_args()


def main() -> None:
    load_dotenv()
    os.environ.setdefault(
        "LANGFUSE_BASE_URL",
        os.getenv("LANGFUSE_NEXTAUTH_URL", "http://127.0.0.1:3000"),
    )
    configure_logging()
    args = parse_args()
    run_managed_prompt(
        prompt_name=args.prompt,
        label=args.label,
        conceito=args.conceito,
        contexto=args.contexto,
        session_id=args.session_id,
        user_id=args.user_id,
    )


if __name__ == "__main__":
    main()
