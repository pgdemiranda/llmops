from __future__ import annotations

import json
import logging
import os
import subprocess
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

LOGGER = logging.getLogger("llmops.fase5_export_dataset")

OUTPUT_PATH = Path("evals/datasets/golden_agent.yaml")

TRACE_QUERY = """
SELECT
    trace_name,
    name,
    session_id,
    input,
    output,
    level
FROM events_full FINAL
WHERE is_deleted = 0
  AND name = 'llmops-agent'
ORDER BY start_time ASC
FORMAT JSONEachRow
"""


def configure_logging() -> None:
    level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        level=getattr(logging, level_name, logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    )


def fetch_agent_traces() -> list[dict[str, Any]]:
    cmd = [
        "docker",
        "exec",
        "llmops-clickhouse",
        "sh",
        "-c",
        (
            'clickhouse-client '
            '--user="$CLICKHOUSE_USER" '
            '--password="$CLICKHOUSE_PASSWORD" '
            f'--query="{TRACE_QUERY.strip()}"'
        ),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    rows: list[dict[str, Any]] = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def build_golden_cases(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen_questions: set[str] = set()
    cases: list[dict[str, Any]] = []

    for row in rows:
        try:
            inp = json.loads(row["input"]) if isinstance(row["input"], str) else row["input"]
            out = json.loads(row["output"]) if isinstance(row["output"], str) else row["output"]
        except (json.JSONDecodeError, TypeError):
            continue

        if not isinstance(inp, dict) or not isinstance(out, dict):
            continue

        question = str(inp.get("question", "")).strip()
        if not question or question in seen_questions:
            continue
        seen_questions.add(question)

        blocked = bool(out.get("blocked", False))
        tools_used = list(out.get("tools_used", []))
        case_type = "guardrail" if blocked else (
            "lakehouse" if "query_lakehouse" in tools_used else "rag"
        )

        cases.append(
            {
                "description": f"[{case_type}] extraido do trace ({row.get('session_id', 'lab')})",
                "vars": {
                    "question": question,
                    "expected_blocked": blocked,
                    "expected_tool": tools_used[0] if tools_used else "",
                    "reference_answer": str(out.get("answer", "")).strip(),
                },
            }
        )
    return cases


def main() -> None:
    load_dotenv()
    configure_logging()
    rows = fetch_agent_traces()
    cases = build_golden_cases(rows)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        yaml.safe_dump(cases, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    LOGGER.info(
        "traces_lidos=%d casos_exportados=%d arquivo=%s",
        len(rows),
        len(cases),
        OUTPUT_PATH,
    )


if __name__ == "__main__":
    main()
