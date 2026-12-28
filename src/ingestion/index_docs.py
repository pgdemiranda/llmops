from __future__ import annotations

import argparse
import hashlib
import logging
import os
import re
import uuid
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from dotenv import load_dotenv
from fastembed import SparseTextEmbedding
from langfuse import get_client, propagate_attributes
from openai import OpenAI
from qdrant_client import QdrantClient, models

LOGGER = logging.getLogger("llmops.index_docs")

COLLECTION_NAME = "llmops_docs"
EMBED_MODEL = "embed-primary"
DENSE_DIM = 1024
SPARSE_MODEL_NAME = "Qdrant/bm25"
HEADING_RE = re.compile(r"^(#{1,3})\s+(.+)$")

SearchMode = Literal["hybrid", "dense", "sparse"]


@dataclass(frozen=True)
class DocumentChunk:
    chunk_id: str
    text: str
    source: str
    section: str
    doc_type: str
    chunk_index: int
    content_hash: str


def configure_logging() -> None:
    level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        level=getattr(logging, level_name, logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    )


def get_qdrant_client() -> QdrantClient:
    return QdrantClient(url=os.getenv("QDRANT_URL", "http://127.0.0.1:6333"))


def get_openai_client() -> OpenAI:
    api_key = os.getenv("LITELLM_VIRTUAL_KEY", "")
    if not api_key:
        raise RuntimeError("Variavel LITELLM_VIRTUAL_KEY nao definida no ambiente/.env.")
    return OpenAI(
        base_url=os.getenv("LITELLM_BASE_URL", "http://127.0.0.1:4000/v1"),
        api_key=api_key,
    )


@lru_cache(maxsize=1)
def get_sparse_model() -> SparseTextEmbedding:
    return SparseTextEmbedding(model_name=SPARSE_MODEL_NAME)


def classify_doc_type(rel_path: str) -> str:
    if rel_path.startswith("docs/fases/"):
        return "phase"
    if rel_path.startswith("docs/leituras/"):
        return "reading"
    return "root"


def split_markdown_sections(content: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    current_heading = "Introducao"
    buffer: list[str] = []

    for line in content.splitlines():
        match = HEADING_RE.match(line.strip())
        if match:
            body = "\n".join(buffer).strip()
            if body:
                sections.append((current_heading, body))
            current_heading = match.group(2).strip()
            buffer = []
        else:
            buffer.append(line)

    tail = "\n".join(buffer).strip()
    if tail:
        sections.append((current_heading, tail))
    return sections


def chunk_text(text: str, max_chars: int = 900, overlap: int = 150) -> list[str]:
    cleaned = text.strip()
    if len(cleaned) <= max_chars:
        return [cleaned] if cleaned else []

    chunks: list[str] = []
    start = 0
    step = max(max_chars - overlap, 1)
    while start < len(cleaned):
        end = start + max_chars
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(cleaned):
            break
        start += step
    return chunks


def load_markdown_chunks(
    repo_root: Path,
    max_chars: int = 900,
    overlap: int = 150,
) -> list[DocumentChunk]:
    candidates = [repo_root / "README.md", repo_root / "AGENTS.md"]
    docs_dir = repo_root / "docs"
    if docs_dir.is_dir():
        candidates.extend(sorted(docs_dir.rglob("*.md")))

    chunks: list[DocumentChunk] = []
    for path in candidates:
        if not path.is_file():
            continue
        rel_path = path.relative_to(repo_root).as_posix()
        doc_type = classify_doc_type(rel_path)
        raw = path.read_text(encoding="utf-8")

        for section_idx, (section, body) in enumerate(split_markdown_sections(raw)):
            for idx, piece in enumerate(chunk_text(body, max_chars=max_chars, overlap=overlap)):
                full_text = f"[{rel_path} | {section}]\n{piece}"
                content_hash = hashlib.sha256(full_text.encode("utf-8")).hexdigest()[:16]
                chunk_id = str(
                    uuid.uuid5(
                        uuid.NAMESPACE_URL,
                        f"{rel_path}:{section_idx}:{section}:{idx}",
                    )
                )
                chunks.append(
                    DocumentChunk(
                        chunk_id=chunk_id,
                        text=full_text,
                        source=rel_path,
                        section=section,
                        doc_type=doc_type,
                        chunk_index=idx,
                        content_hash=content_hash,
                    )
                )
    return chunks


def embed_dense(texts: list[str], batch_size: int = 64) -> list[list[float]]:
    client = get_openai_client()
    vectors: list[list[float]] = []
    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        response = client.embeddings.create(model=EMBED_MODEL, input=batch)
        vectors.extend(item.embedding for item in response.data)
    return vectors


def embed_sparse(texts: list[str]) -> list[models.SparseVector]:
    sparse_model = get_sparse_model()
    return [
        models.SparseVector(
            indices=vec.indices.tolist(),
            values=vec.values.tolist(),
        )
        for vec in sparse_model.embed(texts)
    ]


def ensure_collection(
    client: QdrantClient,
    collection_name: str = COLLECTION_NAME,
    recreate: bool = False,
) -> None:
    if recreate and client.collection_exists(collection_name):
        client.delete_collection(collection_name)

    if not client.collection_exists(collection_name):
        client.create_collection(
            collection_name=collection_name,
            vectors_config={
                "dense": models.VectorParams(
                    size=DENSE_DIM,
                    distance=models.Distance.COSINE,
                )
            },
            sparse_vectors_config={
                "sparse": models.SparseVectorParams(
                    modifier=models.Modifier.IDF,
                )
            },
        )
        for field in ("doc_type", "source"):
            client.create_payload_index(
                collection_name=collection_name,
                field_name=field,
                field_schema=models.PayloadSchemaType.KEYWORD,
            )


def ingest_documents(
    repo_root: Path,
    collection_name: str = COLLECTION_NAME,
    recreate: bool = False,
) -> int:
    qdrant = get_qdrant_client()
    ensure_collection(qdrant, collection_name=collection_name, recreate=recreate)

    chunks = load_markdown_chunks(repo_root)
    if not chunks:
        LOGGER.warning("Nenhum documento Markdown encontrado em %s", repo_root)
        return 0

    texts = [c.text for c in chunks]
    dense_vecs = embed_dense(texts)
    sparse_vecs = embed_sparse(texts)

    points = [
        models.PointStruct(
            id=chunk.chunk_id,
            vector={
                "dense": dense_vecs[i],
                "sparse": sparse_vecs[i],
            },
            payload={
                "text": chunk.text,
                "source": chunk.source,
                "section": chunk.section,
                "doc_type": chunk.doc_type,
                "chunk_index": chunk.chunk_index,
                "content_hash": chunk.content_hash,
            },
        )
        for i, chunk in enumerate(chunks)
    ]

    qdrant.upsert(collection_name=collection_name, points=points, wait=True)
    LOGGER.info(
        "collection=%s chunks_indexed=%d dense_dim=%d sparse_model=%s",
        collection_name,
        len(points),
        DENSE_DIM,
        SPARSE_MODEL_NAME,
    )
    return len(points)


def build_metadata_filter(
    doc_type: str | None = None,
    source: str | None = None,
) -> models.Filter | None:
    conditions: list[models.Condition] = []
    if doc_type:
        conditions.append(
            models.FieldCondition(key="doc_type", match=models.MatchValue(value=doc_type))
        )
    if source:
        conditions.append(
            models.FieldCondition(key="source", match=models.MatchValue(value=source))
        )
    return models.Filter(must=conditions) if conditions else None


def hybrid_search(
    query: str,
    top_k: int = 5,
    mode: SearchMode = "hybrid",
    doc_type: str | None = None,
    source: str | None = None,
    collection_name: str = COLLECTION_NAME,
    session_id: str = "fase3-rag-search",
    user_id: str = "pablo-lab",
    query_vector: list[float] | None = None,
) -> list[dict[str, Any]]:
    qdrant = get_qdrant_client()
    qfilter = build_metadata_filter(doc_type=doc_type, source=source)
    langfuse = get_client()

    tags = ["fase-3", "rag", f"mode:{mode}"]
    if doc_type:
        tags.append(f"doc_type:{doc_type}")

    try:
        with propagate_attributes(
            user_id=user_id,
            session_id=session_id,
            tags=tags,
            trace_name=f"rag-search-{mode}",
        ):
            with langfuse.start_as_current_observation(
                name=f"qdrant-{mode}-search",
                as_type="retriever",
                input={"query": query, "mode": mode, "doc_type": doc_type, "source": source},
                metadata={"collection": collection_name, "top_k": top_k},
            ) as obs:
                if mode == "dense":
                    dense_q = query_vector or embed_dense([query])[0]
                    resp = qdrant.query_points(
                        collection_name=collection_name,
                        query=dense_q,
                        using="dense",
                        query_filter=qfilter,
                        limit=top_k,
                    )
                elif mode == "sparse":
                    sparse_q = embed_sparse([query])[0]
                    resp = qdrant.query_points(
                        collection_name=collection_name,
                        query=sparse_q,
                        using="sparse",
                        query_filter=qfilter,
                        limit=top_k,
                    )
                else:
                    dense_q = query_vector or embed_dense([query])[0]
                    sparse_q = embed_sparse([query])[0]
                    prefetch_limit = max(top_k * 3, 15)
                    resp = qdrant.query_points(
                        collection_name=collection_name,
                        prefetch=[
                            models.Prefetch(
                                query=dense_q,
                                using="dense",
                                filter=qfilter,
                                limit=prefetch_limit,
                            ),
                            models.Prefetch(
                                query=sparse_q,
                                using="sparse",
                                filter=qfilter,
                                limit=prefetch_limit,
                            ),
                        ],
                        query=models.FusionQuery(fusion=models.Fusion.RRF),
                        limit=top_k,
                    )

                hits = [
                    {
                        "score": round(float(pt.score), 4),
                        "source": (pt.payload or {}).get("source", ""),
                        "section": (pt.payload or {}).get("section", ""),
                        "doc_type": (pt.payload or {}).get("doc_type", ""),
                        "text": (pt.payload or {}).get("text", ""),
                    }
                    for pt in resp.points
                ]
                obs.update(
                    output=[
                        {
                            "score": h["score"],
                            "source": h["source"],
                            "section": h["section"],
                        }
                        for h in hits
                    ]
                )
    finally:
        langfuse.flush()

    return hits


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Ingestao e busca hibrida (denso + BM25) no Qdrant."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    ingest_p = subparsers.add_parser("ingest", help="Indexa documentos Markdown no Qdrant.")
    ingest_p.add_argument("--root", type=Path, default=Path("."), help="Diretorio raiz do repo.")
    ingest_p.add_argument("--recreate", action="store_true", help="Recria a colecao do zero.")

    search_p = subparsers.add_parser("search", help="Executa consulta densa, esparsa ou hibrida.")
    search_p.add_argument("query", help="Texto da consulta.")
    search_p.add_argument("--mode", choices=["hybrid", "dense", "sparse"], default="hybrid")
    search_p.add_argument("--top-k", type=int, default=3)
    search_p.add_argument("--doc-type", default=None, help="Filtro: phase, reading ou root.")
    search_p.add_argument("--source", default=None, help="Filtro por caminho relativo exato.")
    return parser.parse_args()


def main() -> None:
    load_dotenv()
    os.environ.setdefault(
        "LANGFUSE_BASE_URL",
        os.getenv("LANGFUSE_NEXTAUTH_URL", "http://127.0.0.1:3000"),
    )
    configure_logging()
    args = parse_args()

    if args.command == "ingest":
        ingest_documents(repo_root=args.root.resolve(), recreate=args.recreate)
    else:
        hits = hybrid_search(
            query=args.query,
            top_k=args.top_k,
            mode=args.mode,
            doc_type=args.doc_type,
            source=args.source,
        )
        for rank, hit in enumerate(hits, start=1):
            snippet = hit["text"].replace("\n", " ")[:180]
            LOGGER.info(
                "rank=%d mode=%s score=%.4f doc_type=%s source=%s section=%s snippet=%s",
                rank,
                args.mode,
                hit["score"],
                hit["doc_type"],
                hit["source"],
                hit["section"],
                snippet,
            )


if __name__ == "__main__":
    main()
