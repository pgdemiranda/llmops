from __future__ import annotations

import argparse
import logging
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any

from dotenv import load_dotenv
from langfuse import get_client, propagate_attributes
from qdrant_client import QdrantClient, models

from src.ingestion.index_docs import (
    DENSE_DIM,
    configure_logging,
    embed_dense,
    get_openai_client,
    get_qdrant_client,
    hybrid_search,
)

LOGGER = logging.getLogger("llmops.semantic_cache")

CACHE_COLLECTION_NAME = "llmops_semantic_cache"
DEFAULT_THRESHOLD = 0.75
DEFAULT_TTL_SECONDS = 86_400


@dataclass(frozen=True)
class CacheLookupResult:
    hit: bool
    similarity: float
    response: str | None = None
    cached_query: str | None = None
    saved_tokens: int = 0


@dataclass(frozen=True)
class AnswerResult:
    query: str
    answer: str
    cache_hit: bool
    similarity: float
    latency_ms: float
    llm_tokens: int
    saved_tokens: int
    sources: list[str]


class SemanticCache:
    """Cache semantico isolado no Qdrant com invalidacao por modelo, prompt e TTL."""

    def __init__(
        self,
        client: QdrantClient | None = None,
        collection_name: str = CACHE_COLLECTION_NAME,
    ) -> None:
        self.client = client or get_qdrant_client()
        self.collection_name = collection_name

    def ensure_collection(self, recreate: bool = False) -> None:
        if recreate and self.client.collection_exists(self.collection_name):
            self.client.delete_collection(self.collection_name)

        if not self.client.collection_exists(self.collection_name):
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=DENSE_DIM,
                    distance=models.Distance.COSINE,
                ),
            )
            for field, schema in (
                ("model", models.PayloadSchemaType.KEYWORD),
                ("prompt_name", models.PayloadSchemaType.KEYWORD),
                ("prompt_version", models.PayloadSchemaType.INTEGER),
                ("created_at", models.PayloadSchemaType.FLOAT),
            ):
                self.client.create_payload_index(
                    collection_name=self.collection_name,
                    field_name=field,
                    field_schema=schema,
                )

    def clear(self) -> None:
        self.ensure_collection(recreate=True)
        LOGGER.info("collection=%s status=cleared", self.collection_name)

    def lookup(
        self,
        query_vector: list[float],
        model: str,
        prompt_name: str,
        prompt_version: int,
        threshold: float = DEFAULT_THRESHOLD,
        ttl_seconds: int = DEFAULT_TTL_SECONDS,
    ) -> CacheLookupResult:
        self.ensure_collection()
        min_created_at = time.time() - ttl_seconds
        cache_filter = models.Filter(
            must=[
                models.FieldCondition(key="model", match=models.MatchValue(value=model)),
                models.FieldCondition(
                    key="prompt_name", match=models.MatchValue(value=prompt_name)
                ),
                models.FieldCondition(
                    key="prompt_version", match=models.MatchValue(value=prompt_version)
                ),
                models.FieldCondition(
                    key="created_at", range=models.Range(gte=min_created_at)
                ),
            ]
        )

        resp = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            query_filter=cache_filter,
            limit=1,
        )
        if not resp.points:
            return CacheLookupResult(hit=False, similarity=0.0)

        top = resp.points[0]
        similarity = round(float(top.score), 4)
        payload = top.payload or {}
        if similarity >= threshold:
            return CacheLookupResult(
                hit=True,
                similarity=similarity,
                response=str(payload.get("response", "")),
                cached_query=str(payload.get("query", "")),
                saved_tokens=int(payload.get("total_tokens", 0)),
            )

        return CacheLookupResult(
            hit=False,
            similarity=similarity,
            cached_query=str(payload.get("query", "")),
        )

    def store(
        self,
        query: str,
        query_vector: list[float],
        response: str,
        model: str,
        prompt_name: str,
        prompt_version: int,
        total_tokens: int,
        sources: list[str],
    ) -> None:
        self.ensure_collection()
        point_id = str(
            uuid.uuid5(
                uuid.NAMESPACE_URL,
                f"{model}:{prompt_name}:v{prompt_version}:{query.strip().lower()}",
            )
        )
        point = models.PointStruct(
            id=point_id,
            vector=query_vector,
            payload={
                "query": query,
                "response": response,
                "model": model,
                "prompt_name": prompt_name,
                "prompt_version": prompt_version,
                "total_tokens": total_tokens,
                "sources": sources,
                "created_at": time.time(),
            },
        )
        self.client.upsert(
            collection_name=self.collection_name,
            points=[point],
            wait=True,
        )


def answer_with_cache(
    query: str,
    model: str = "chat-primary",
    prompt_name: str = "rag-qa",
    prompt_version: int = 1,
    threshold: float = DEFAULT_THRESHOLD,
    ttl_seconds: int = DEFAULT_TTL_SECONDS,
    top_k: int = 3,
    session_id: str = "fase3-semantic-cache",
    user_id: str = "pablo-lab",
    cache: SemanticCache | None = None,
) -> AnswerResult:
    t0 = time.perf_counter()
    semantic_cache = cache or SemanticCache()
    langfuse = get_client()

    query_vector = embed_dense([query])[0]
    lookup = semantic_cache.lookup(
        query_vector=query_vector,
        model=model,
        prompt_name=prompt_name,
        prompt_version=prompt_version,
        threshold=threshold,
        ttl_seconds=ttl_seconds,
    )

    if lookup.hit and lookup.response is not None:
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        try:
            with propagate_attributes(
                user_id=user_id,
                session_id=session_id,
                tags=["fase-3", "semantic-cache", "cache:hit"],
                trace_name="rag-semantic-cache-hit",
            ):
                with langfuse.start_as_current_observation(
                    name="semantic-cache-lookup",
                    as_type="span",
                    input={"query": query, "threshold": threshold},
                    output={
                        "hit": True,
                        "similarity": lookup.similarity,
                        "cached_query": lookup.cached_query,
                        "saved_tokens": lookup.saved_tokens,
                    },
                    metadata={
                        "model": model,
                        "prompt_name": prompt_name,
                        "prompt_version": prompt_version,
                    },
                ):
                    pass
        finally:
            langfuse.flush()

        return AnswerResult(
            query=query,
            answer=lookup.response,
            cache_hit=True,
            similarity=lookup.similarity,
            latency_ms=latency_ms,
            llm_tokens=0,
            saved_tokens=lookup.saved_tokens,
            sources=[],
        )

    hits = hybrid_search(
        query=query,
        top_k=top_k,
        mode="hybrid",
        session_id=session_id,
        user_id=user_id,
        query_vector=query_vector,
    )
    context_blocks = "\n\n".join(hit["text"] for hit in hits)
    sources = [f"{hit['source']}#{hit['section']}" for hit in hits]

    messages = [
        {
            "role": "system",
            "content": (
                "Voce e um engenheiro de LLMOps objetivo. Responda em portugues "
                "em no maximo 2 frases usando apenas o contexto fornecido. Sem emojis."
            ),
        },
        {
            "role": "user",
            "content": f"Contexto:\n{context_blocks}\n\nPergunta: {query}",
        },
    ]

    llm_client = get_openai_client()
    response = llm_client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.1,
        max_tokens=160,
        extra_body={
            "metadata": {
                "session_id": session_id,
                "trace_user_id": user_id,
                "trace_name": "rag-semantic-cache-miss",
                "tags": ["fase-3", "semantic-cache", "cache:miss"],
            }
        },
    )
    answer = response.choices[0].message.content or ""
    total_tokens = int(response.usage.total_tokens) if response.usage else 0

    semantic_cache.store(
        query=query,
        query_vector=query_vector,
        response=answer,
        model=model,
        prompt_name=prompt_name,
        prompt_version=prompt_version,
        total_tokens=total_tokens,
        sources=sources,
    )

    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return AnswerResult(
        query=query,
        answer=answer,
        cache_hit=False,
        similarity=lookup.similarity,
        latency_ms=latency_ms,
        llm_tokens=total_tokens,
        saved_tokens=0,
        sources=sources,
    )


def run_benchmark(
    threshold: float = DEFAULT_THRESHOLD,
    prompt_version: int = 1,
    clear_first: bool = True,
) -> dict[str, Any]:
    cache = SemanticCache()
    if clear_first:
        cache.clear()

    # 3 perguntas base (esperado: MISS), 3 parafrases (esperado: HIT), 2 distintas (esperado: MISS)
    cases: list[tuple[str, str]] = [
        ("seed-1", "Qual politica de retencao foi aplicada no ClickHouse e no Silo?"),
        ("seed-2", "Por que o Input e Output apareceram vazios no Langfuse com LiteLLM OTel v2?"),
        ("seed-3", "Qual modelo local roda no grimnir e qual e o fallback externo?"),
        ("paraphrase-1", "Como configuramos a expiracao de dados no ClickHouse e no bucket S3?"),
        ("paraphrase-2", "O que causou Input e Output como No value no Langfuse usando OTel v2?"),
        ("paraphrase-3", "Quais modelos sao usados no Ollama do grimnir e no fallback do OpenRouter?"),
        ("distinct-1", "Qual comando cria os bancos litellm e langfuse no PostgreSQL?"),
        ("distinct-2", "Quais capitulos do livro Evals for AI Engineers cobrem agentes e tools?"),
    ]

    results: list[tuple[str, AnswerResult]] = []
    for label, question in cases:
        res = answer_with_cache(
            query=question,
            prompt_version=prompt_version,
            threshold=threshold,
            session_id="fase3-cache-benchmark",
            cache=cache,
        )
        results.append((label, res))
        LOGGER.info(
            "case=%s hit=%s similarity=%.4f latency_ms=%.1f llm_tokens=%d saved_tokens=%d answer=%s",
            label,
            res.cache_hit,
            res.similarity,
            res.latency_ms,
            res.llm_tokens,
            res.saved_tokens,
            res.answer.replace("\n", " ")[:140],
        )

    hits = [r for _, r in results if r.cache_hit]
    misses = [r for _, r in results if not r.cache_hit]
    paraphrase_hits = [r for lbl, r in results if lbl.startswith("paraphrase-") and r.cache_hit]
    false_positives = [r for lbl, r in results if lbl.startswith("distinct-") and r.cache_hit]

    hit_rate = (len(hits) / len(results)) * 100.0 if results else 0.0
    avg_hit_ms = sum(r.latency_ms for r in hits) / len(hits) if hits else 0.0
    avg_miss_ms = sum(r.latency_ms for r in misses) / len(misses) if misses else 0.0
    tokens_used = sum(r.llm_tokens for r in misses)
    tokens_saved = sum(r.saved_tokens for r in hits)
    token_savings_pct = (
        (tokens_saved / (tokens_used + tokens_saved)) * 100.0
        if (tokens_used + tokens_saved) > 0
        else 0.0
    )

    summary = {
        "threshold": threshold,
        "total_queries": len(results),
        "hits": len(hits),
        "misses": len(misses),
        "paraphrase_hits": len(paraphrase_hits),
        "false_positives": len(false_positives),
        "hit_rate_pct": round(hit_rate, 1),
        "avg_hit_ms": round(avg_hit_ms, 1),
        "avg_miss_ms": round(avg_miss_ms, 1),
        "tokens_used": tokens_used,
        "tokens_saved": tokens_saved,
        "token_savings_pct": round(token_savings_pct, 1),
    }
    LOGGER.info("benchmark_summary=%s", summary)
    return summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Cache semantico no Qdrant integrado ao RAG hibrido e LiteLLM."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    ask_p = subparsers.add_parser("ask", help="Consulta com cache semantico + RAG + LLM.")
    ask_p.add_argument("query", help="Pergunta do usuario.")
    ask_p.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    ask_p.add_argument("--prompt-version", type=int, default=1)
    ask_p.add_argument("--model", default="chat-primary")

    bench_p = subparsers.add_parser(
        "benchmark", help="Executa bateria controlada medindo hit rate e economia de tokens."
    )
    bench_p.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    bench_p.add_argument("--prompt-version", type=int, default=1)
    bench_p.add_argument("--no-clear", action="store_true")

    subparsers.add_parser("clear", help="Limpa a colecao llmops_semantic_cache.")
    return parser.parse_args()


def main() -> None:
    load_dotenv()
    os.environ.setdefault(
        "LANGFUSE_BASE_URL",
        os.getenv("LANGFUSE_NEXTAUTH_URL", "http://127.0.0.1:3000"),
    )
    configure_logging()
    args = parse_args()

    if args.command == "clear":
        SemanticCache().clear()
    elif args.command == "ask":
        res = answer_with_cache(
            query=args.query,
            model=args.model,
            prompt_version=args.prompt_version,
            threshold=args.threshold,
        )
        LOGGER.info(
            "hit=%s similarity=%.4f latency_ms=%.1f llm_tokens=%d saved_tokens=%d answer=%s",
            res.cache_hit,
            res.similarity,
            res.latency_ms,
            res.llm_tokens,
            res.saved_tokens,
            res.answer,
        )
    else:
        run_benchmark(
            threshold=args.threshold,
            prompt_version=args.prompt_version,
            clear_first=not args.no_clear,
        )


if __name__ == "__main__":
    main()
