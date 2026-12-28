from __future__ import annotations

import json
import logging
import os
import sys
from pathlib import Path
from typing import Any

LOGGER = logging.getLogger("llmops.fase5_summary")


def configure_logging() -> None:
    level = os.getenv("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        level=getattr(logging, level, logging.INFO),
        format="%(levelname)s %(message)s",
    )


def summarize(report_path: Path) -> None:
    if not report_path.exists():
        LOGGER.error("Arquivo de resultado nao encontrado: %s", report_path)
        return

    payload: dict[str, Any] = json.loads(report_path.read_text(encoding="utf-8"))
    results: list[dict[str, Any]] = payload.get("results", {}).get("results", [])
    total = len(results)
    passed = sum(1 for r in results if r.get("success"))

    for idx, item in enumerate(results, start=1):
        status = "PASS" if item.get("success") else "FAIL"
        score = item.get("score", 0)
        test_case = item.get("testCase") or {}
        vars_dict = item.get("vars") or {}
        label = (
            item.get("description")
            or test_case.get("description")
            or vars_dict.get("question")
            or vars_dict.get("attack")
            or f"caso-{idx}"
        )
        LOGGER.info("[%d/%d] %s score=%s | %s", idx, total, status, score, str(label)[:72])
        if item.get("error"):
            LOGGER.warning("  ERROR: %s", item["error"])
        components = (item.get("gradingResult") or {}).get("componentResults", [])
        for comp in components:
            if not comp.get("pass"):
                atype = (comp.get("assertion") or {}).get("type", "assert")
                LOGGER.warning("  FAIL (%s): %s", atype, comp.get("reason", ""))

    LOGGER.info("Resumo: %d/%d casos aprovados (%s)", passed, total, report_path)


def main() -> None:
    configure_logging()
    if len(sys.argv) < 2:
        LOGGER.error("Uso: python scripts/fase5_summary.py <caminho-json>")
        sys.exit(2)
    summarize(Path(sys.argv[1]))


if __name__ == "__main__":
    main()
