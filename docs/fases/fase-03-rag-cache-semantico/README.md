# Fase 3 — RAG Híbrido e Cache Semântico (Qdrant)

[Voltar ao índice principal](../../../README.md) | Fase anterior: [Fase 2 — Observabilidade e Gestão de Prompts](../fase-02-observabilidade-prompts/README.md) | Próxima fase: [Fase 4 — Agente com Tool Calling e Guardrails](../fase-04-agente-guardrails/README.md)

## Resumo

Adição do **Qdrant (`v1.21.0`)** como banco vetorial leve em Rust no `mimir` (`512M` de teto) e de embeddings densos locais (**`bge-m3`**, 1024 dimensões) no Ollama do `grimnir`, roteados via LiteLLM Proxy (`embed-primary`). A fase implementa duas coleções isoladas no Qdrant: `llmops_docs` para **busca híbrida** (vetores densos + vetores esparsos `Qdrant/bm25` com `Modifier.IDF`, fusão **RRF** e filtros de metadados) e `llmops_semantic_cache` para **cache semântico** com invalidação por modelo, versão de prompt e TTL.

> Duas comprovações empíricas resumem a fase: na busca por termos exatos (`Code: 344 enable_full_text_index`), o esparso BM25+IDF deu separação de `25,22` vs. `10,00` e o RRF cravou `1,0000` vs. `0,3611` onde o denso quase empatou (`0,4988` vs. `0,4882`); e no cache semântico, calibrar o limiar do `bge-m3` em `0,75` entregou **40x menos latência** (`46,3 ms` vs. `1.860,6 ms`) e **29,1% de economia de tokens** com **zero falsos positivos**.

## Sumário

- [O que foi construído](#o-que-foi-construído)
- [Como cada peça se conecta](#como-cada-peça-se-conecta)
- [Decisões e incidentes](#decisões-e-incidentes)
- [Como reproduzir](#como-reproduzir)
- [Resultados e evidências](#resultados-e-evidências)
- [Leituras relacionadas](#leituras-relacionadas)

## O que foi construído

- **Serviço Qdrant e embeddings no gateway:** container `llmops-qdrant` (`qdrant/qdrant:v1.21.0`, `512M`, porta `6333`, volume `qdrant_data`) e alias `embed-primary` (`ollama/bge-m3` no `grimnir`) — [docker-compose.yml](../../../docker-compose.yml), [config/litellm_config.yaml](../../../config/litellm_config.yaml), [.env.example](../../../.env.example) e [Makefile](../../../Makefile)
- **Ingestão idempotente e busca híbrida:** chunking consciente de seções Markdown com *overlap*, IDs determinísticos (`uuid5`), vetores `dense` (1024 `COSINE`) + `sparse` (`Qdrant/bm25` + `Modifier.IDF`), índices de payload (`doc_type`, `source`), busca via `Prefetch` + `Fusion.RRF` e spans `as_type="retriever"` no Langfuse v4 — [src/ingestion/index_docs.py](../../../src/ingestion/index_docs.py) e [pyproject.toml](../../../pyproject.toml)
- **Cache semântico com benchmark e invalidação:** coleção separada `llmops_semantic_cache`, reuso do embedding da pergunta no `cache:miss`, filtros obrigatórios por `model`, `prompt_name`, `prompt_version` e `created_at` (TTL), tracing `cache:hit`/`cache:miss` no Langfuse v4 e suíte de benchmark — [src/cache/semantic_cache.py](../../../src/cache/semantic_cache.py)

## Como cada peça se conecta

| Componente / Coleção | Interface / Escopo | Limite RAM | Papel na Fase |
| :--- | :--- | :---: | :--- |
| `llmops-qdrant` (`v1.21.0`) | `${BIND_ADDR:-127.0.0.1}:6333` (`llmops-net`) | `512M` | Armazena as coleções `llmops_docs` (denso+BM25) e `llmops_semantic_cache` (denso). |
| `llmops-litellm` (`embed-primary`) | `POST /v1/embeddings` | `1024M` | Roteia embeddings para `ollama/bge-m3` no `grimnir` com autenticação por chave virtual e rate limit. |
| `fastembed` (`Qdrant/bm25`) | *in-process* CPU (`mimir`) | sob demanda | Gera vetores esparsos lexicais em Python sem precisar de servidor Elasticsearch. |
| `src/ingestion/index_docs.py` | CLI (`make ingest`, `search`) + API Python | sob demanda | Indexa documentos Markdown de forma idempotente e expõe `hybrid_search(...)` reutilizável na Fase 4. |
| `src/cache/semantic_cache.py` | CLI (`ask`, `benchmark`, `clear`) + API Python | sob demanda | Intercepta perguntas semanticamente equivalentes antes de acionar RAG + LLM. |

1. `make ingest` lê os arquivos Markdown do repositório (`README.md`, `AGENTS.md`, `docs/**/*.md`), fatia por seções com *overlap*, gera embeddings densos em lotes de `64` via `embed-primary` e vetores esparsos via `Qdrant/bm25`, e faz `upsert` idempotente em `llmops_docs`.
2. Em tempo de consulta (`answer_with_cache`), a pergunta gera **um único** vetor denso (`bge-m3`) e consulta `llmops_semantic_cache` filtrando por `model`, `prompt_name`, `prompt_version` e TTL.
3. Em **`cache:hit`** (`similarity >= 0.75`), devolve a resposta em `~46 ms` com `0` tokens de LLM e registra span `cache:hit` no Langfuse v4.
4. Em **`cache:miss`**, reutiliza o mesmo `query_vector` em `hybrid_search` (`Prefetch` denso + esparso -> `Fusion.RRF` em `llmops_docs`), envia o contexto recuperado ao LiteLLM (`chat-primary`), armazena o par pergunta/resposta no cache e retorna.

## Decisões e incidentes

- **Duas coleções separadas no Qdrant (`llmops_docs` vs. `llmops_semantic_cache`):** evita contaminar o cálculo de `Modifier.IDF` do BM25 dos documentos com perguntas repetidas do cache, separa ciclos de vida (limpar cache não re-indexa documentos) e impede que respostas em cache sejam recuperadas como fontes documentais.
- **Colisão de 1 chunk no `uuid5` (`152` chunks -> `151` pontos):** duas subseções num mesmo arquivo Markdown compartilhavam o mesmo título. Corrigido incluindo `section_idx` na chave do `uuid5` (`rel_path:section_idx:section:idx`), resultando em `152` chunks = `152` pontos únicos após `ingest --recreate`.
- **Rate limit da chave virtual (`rpm_limit: 20`) e tamanho de lote:** duas execuções seguidas de `make ingest` com `batch_size=16` dispararam `20` chamadas `/v1/embeddings`, acionando `HTTP 429 Too Many Requests` na 21ª chamada (validando na prática o rate limit do LiteLLM). Elevado `batch_size` para `64` (reduzindo `make ingest` de `10` para `3` requisições) e reaproveitado `query_vector` entre cache lookup e `hybrid_search`.
- **Calibração empírica do limiar no `bge-m3` (`0.85` -> `0.75`):** em `0.85`, paráfrases reais em português (`0.8347` e `0.7672`) deram *miss*; em `0.75`, acertaram `2/3` das paráfrases mantendo `0` falsos positivos (`distinct-1 = 0.6375`, `distinct-2 = 0.3325`). A paráfrase muito distante lexicalmente (`0.5648`, trocando *"política de retenção / Silo"* por *"expiração de dados / bucket S3"*) ilustra o limite seguro de um cache puramente vetorial.
- **Invalidação automática por versão de prompt:** testar a mesma pergunta de `seed-1` com `--prompt-version 2` retornou `hit=False` (`similarity=0.0000`), provando isolamento seguro quando um prompt é promovido no Langfuse.

## Como reproduzir

```bash
# 1. Subir nucleo compartilhado e stack llmops (incluindo Qdrant v1.21.0)
make up-core
make up
curl -sf http://127.0.0.1:6333/readyz && echo ""

# 2. Indexar corpus Markdown no Qdrant (idempotente)
make ingest

# 3. Comparar busca densa, esparsa (BM25+IDF), hibrida (RRF) e filtro por metadados
uv run python -m src.ingestion.index_docs search "Code: 344 enable_full_text_index" --mode dense --top-k 3
uv run python -m src.ingestion.index_docs search "Code: 344 enable_full_text_index" --mode sparse --top-k 3
uv run python -m src.ingestion.index_docs search "Code: 344 enable_full_text_index" --mode hybrid --top-k 3
uv run python -m src.ingestion.index_docs search "avaliar falhas de recuperacao no RAG" --mode hybrid --doc-type reading --top-k 3

# 4. Rodar benchmark do cache semantico e validar invalidacao por versao de prompt
uv run python -m src.cache.semantic_cache benchmark
uv run python -m src.cache.semantic_cache ask "Qual politica de retencao foi aplicada no ClickHouse e no Silo?" --prompt-version 2
```

## Resultados e evidências

- **Indexação (`llmops_docs`):** `152` chunks indexados em `3` lotes (`~2s`), `status=green`, `points_count=152`, `dense_dim=1024`, `sparse_model=Qdrant/bm25`.
- **Comparação Denso vs. Esparso vs. Híbrido (`Code: 344 enable_full_text_index`):**
  - `dense`: #1 `0.4988` vs. #2 `0.4882` (margem mínima).
  - `sparse` (BM25+IDF): #1 `25.2189` vs. #2 `9.9953` (2,5x).
  - `hybrid` (RRF): #1 `1.0000` vs. #2 `0.3611` (2,8x).
- **Benchmark de Cache Semântico (`threshold=0.75`, 8 consultas):**
  - `hits=2`, `misses=6`, `hit_rate=25,0%` (`2/3` paráfrases), `false_positives=0`.
  - Latência média: **`46,3 ms` (`cache:hit`)** vs. **`1.860,6 ms` (`cache:miss`)** — **40x mais rápido no hit**.
  - Tokens: `5.457` usados, **`2.244` economizados (`29,1%` de economia)**.
- **Recursos medidos (`docker stats --no-stream` + `df -h /`):**
  - `llmops-qdrant` (`v1.21.0`): `190,9 MiB / 512 MiB` (37,3%)
  - `llmops-litellm`: `860,1 MiB / 1 GiB` (84,0%)
  - `llmops-langfuse-web`: `523,9 MiB / 1,5 GiB` (34,1%)
  - `llmops-langfuse-worker`: `371,5 MiB / 1,25 GiB` (29,0%)
  - `llmops-clickhouse`: `527,4 MiB / 2 GiB` (25,8%)
  - Total `llmops`: **~2,42 GiB** | Disco `/dev/nvme0n1p2`: `42G / 221G` (20%, `169G` livres).

## Leituras relacionadas

- [AI Engineering (O'Reilly, 2025)](../../leituras/ai-engineering.md) — Cap. 6 (*RAG*, pp. 253–274) e Cap. 10 (Step 1 contexto p. 450; Step 4 cache pp. 460–462).
- [Evals for AI Engineers (O'Reilly, 2026)](../../leituras/evals-for-ai-engineers.md) — Cap. 7 (*Evaluating Retrieval-Augmented Generation*).
- [Machine Learning Platform Engineering (Manning, 2026)](../../leituras/machine-learning-platform-engineering.md) — Seção `13.4` (*Caching strategies*, pp. 446–448).
- [Building ML Systems with a Feature Store (O'Reilly, 2025)](../../leituras/building-ml-systems-with-a-feature-store.md) — Cap. 12 (pp. 359–360) e Cap. 14 (*Monitoring Vector Embeddings*, p. 432).
