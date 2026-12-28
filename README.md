# LLMOps: Gateway Híbrido, Observabilidade, RAG, Agentes e Evals

<p align="right">Pablo Gomes de Miranda</p>

## Resumo

Laboratório prático de LLMOps e AI Engineering em hardware enxuto, combinando nó de controle 24/7 (`mimir`: i3-1215U, 15 GiB RAM + zram, NVMe 238,5 GiB, Debian 13) e nó de inferência sob demanda (`grimnir`: RTX 5060 Ti 16 GB servindo Ollama via Tailscale). O projeto mantém ciclo de vida desacoplado de `~/projects/pessoal/dataops` e `~/projects/pessoal/mlops`, reutilizando apenas `PostgreSQL`, `pgsty/silo` e `Redis` via rede externa `lakehouse-net`, sem Kubernetes nem clusters JVM pesados.

## Arquitetura e Workflow

```mermaid
flowchart TB
    client["Cliente / Aplicacao / CLI"]

    subgraph mimir["mimir (Controle 24/7)"]
        subgraph llmops_net["Rede llmops-net"]
            litellm["LiteLLM Proxy (:4000) - chaves virtuais, budget e roteamento"]
            lf_web["Langfuse Web (:3000) - UI, OTLP e prompts"]
            lf_worker["Langfuse Worker (:3030) - ingestao assincrona"]
            ch[("ClickHouse (low_footprint) - traces OLAP")]
            qdrant[("Qdrant (:6333) - RAG hibrido e cache semantico")]
            agent["Agente FastAPI (:8088) + Guardrails + Pydantic"]
            evals["Promptfoo (CLI) - evals e red-team (0 MiB em repouso)"]
        end

        subgraph lakehouse_net["Rede externa lakehouse-net (dataops / mlops)"]
            pg[("PostgreSQL 17 - bancos litellm e langfuse")]
            silo[("Pigsty Silo S3 - bucket llmops")]
            redis[("Redis 7.4 - DB 1 BullMQ")]
            iceberg[("Iceberg / Lakekeeper + DuckDB read-only (dataops)")]
        end
    end

    subgraph grimnir["grimnir (GPU sob demanda via Tailscale)"]
        ollama["Ollama (:11434) - qwen2.5:14b + bge-m3"]
    end

    openrouter["OpenRouter (API externa) - fallback em cascata"]

    client -->|"OpenAI API + Virtual Key"| litellm
    client -->|"RAG hibrido + cache"| qdrant
    client -->|"HTTP / CLI (POST /chat)"| agent
    agent -->|"search_docs"| qdrant
    agent -->|"SELECT read-only"| iceberg
    agent -->|"traces agent/tool/guardrail"| lf_web
    agent -->|"tool calling"| litellm

    litellm -->|"chat-primary + embed-primary (Tailscale)"| ollama
    litellm -->|"fallback automatico"| openrouter
    litellm -->|"chaves e budgets"| pg
    litellm -->|"OTLP (langfuse_otel)"| lf_web

    lf_web -->|"metadados e prompts"| pg
    lf_web -->|"eventos S3"| silo
    lf_web -->|"fila BullMQ"| redis
    lf_worker -->|"consome fila"| redis
    lf_worker -->|"le eventos"| silo
    lf_worker -->|"persiste traces"| ch
    lf_web -->|"consultas"| ch

    evals -->|"extrai golden datasets (ClickHouse)"| ch
    evals -->|"executa agente (agent_provider)"| agent
    evals -->|"LLM-as-a-judge (llm-rubric)"| litellm
```

Legenda: fluxo completo ativo das Fases 1 a 5 (execução sob demanda para FastAPI e Promptfoo).

## Stack

| Camada | Ferramenta |
| :--- | :--- |
| Infraestrutura compartilhada (`dataops` / `mlops`) | PostgreSQL 17 (`litellm` / `langfuse`), Pigsty Silo (bucket `llmops`), Lakekeeper (`lakehouse`), Redis 7.4 (DB `1`) |
| Gateway LLM híbrido | LiteLLM Proxy (chaves virtuais, budgets, roteamento `grimnir` -> fallback externo) |
| Observabilidade e gestão de prompts | Langfuse v4 (`langfuse-web`, `langfuse-worker`, ClickHouse 25.12 enxuto — `events_full`) |
| Inferência local sob demanda | Ollama no `grimnir` via Tailscale (`qwen2.5:14b` + `bge-m3`) |
| Busca híbrida e cache semântico | Qdrant `v1.21.0` (denso `bge-m3` + esparso `Qdrant/bm25` + RRF) |
| Aplicação e agente | Python + FastAPI + Pydantic v2 + DuckDB `2.0.1` read-only (Iceberg do `dataops`) |
| Evals e red-teaming | Promptfoo `0.128.0` (Node 24 via `nvm`, CLI sob demanda / `systemd --user` timer opcional, zero RAM residente) |
| Ambiente Python e automação | `uv` (Python 3.12) e `Makefile` |

## Livros Âncoras

Ver [guia consolidado sem sobreposição entre os 4 livros](docs/leituras/README.md):

- **Principal:** [*AI Engineering: Building Applications with Foundation Models* (O'Reilly, 2025)](docs/leituras/ai-engineering.md)
- **Principal (Evals):** [*Evals for AI Engineers* (O'Reilly, 2026)](docs/leituras/evals-for-ai-engineers.md)
- **Apoio:** [*Machine Learning Platform Engineering* (Manning, 2026 — Caps. 12 e 13)](docs/leituras/machine-learning-platform-engineering.md)
- **Apoio:** [*Building Machine Learning Systems with a Feature Store* (O'Reilly, 2025 — Caps. 12 a 14)](docs/leituras/building-ml-systems-with-a-feature-store.md)

## Fases do Laboratório

| Fase | Status | Resumo |
| :--- | :--- | :--- |
| [Fase 1 — Gateway Híbrido (`mimir` + `grimnir`)](docs/fases/fase-01-gateway-hibrido/README.md) | Concluída | LiteLLM Proxy + base do Langfuse v4 (`web`, `worker`, ClickHouse 25.12 enxuto), bancos `litellm`/`langfuse`, bucket `llmops`, chaves virtuais, budget e fallback `grimnir` -> API externa. |
| [Fase 2 — Observabilidade e Gestão de Prompts](docs/fases/fase-02-observabilidade-prompts/README.md) | Concluída | Migração para Langfuse v4 (`4.105.0`) + ClickHouse `25.12.11.4` (`events_full`/`events_core`), traces OTLP com Input/Output, prompts versionados com labels (`production`/`staging`) via `uv` e retenção dupla de 14 dias (ClickHouse TTL + Silo ILM). |
| [Fase 3 — RAG Híbrido e Cache Semântico](docs/fases/fase-03-rag-cache-semantico/README.md) | Concluída | Qdrant `v1.21.0`, ingestão híbrida (`bge-m3` + `Qdrant/bm25` + RRF + metadados) em `index_docs.py` e cache semântico calibrado em `semantic_cache.py` (`46,3 ms` no hit, `29,1%` economia de tokens). |
| [Fase 4 — Agente com Tool Calling e Guardrails](docs/fases/fase-04-agente-guardrails/README.md) | Concluída | Agente (`agent.py`) + API FastAPI (`api.py`) com Pydantic v2, guardrails determinísticos (input + SQL read-only), `search_docs` no Qdrant, leitura DuckDB sobre Iceberg do `dataops` e recuperação observável de tool calls malformadas. |
| [Fase 5 — Evals Contínuos e Red-Teaming](docs/fases/fase-05-evals-redteam/README.md) | Concluída | Golden dataset extraído dos traces do ClickHouse, suíte Promptfoo `0.128.0` (`make eval` `6/6`, `make redteam` `7/8 -> 8/8` pós-hardening de extração de system prompt) e templates opcionais de `systemd timer`. |

## Documentação Complementar

- [Implementação em Cloud](docs/arquitetura-cloud.md) — mapa de equivalência por camada e estratégias arquiteturais (stack portátil e workflow nativo) para AWS, GCP e Azure.

## Operação do Laboratório

### 1. Subir núcleo compartilhado e provisionar bancos
```bash
make up-core
make init-db
```

### 2. Subir e validar a stack do `llmops`
```bash
make up
make apply-ttl
make ps
make stats
make check-gateway
make check-grimnir
make ingest
make chat Q="Qual foi a receita por customer_tier na gold daily_revenue?"
make api
make eval
make redteam
```

### 3. Encerrar preservando dados
```bash
make down
```

### 4. Remoção total (opcional — apaga dados e volumes locais do `llmops`)
```bash
docker compose down -v
```

## Estrutura do Repositório

```text
llmops/
├── AGENTS.md
├── README.md
├── Makefile
├── docker-compose.yml
├── .env.example
├── .python-version
├── pyproject.toml
├── config/
│   ├── litellm_config.yaml
│   └── clickhouse/
│       └── low_footprint.xml
├── infra/
│   ├── clickhouse/apply_ttl.sh
│   ├── postgres/init.sh
│   ├── silo/init.sh
│   └── systemd/
│       ├── llmops-eval.service
│       └── llmops-eval.timer
├── scripts/
│   ├── fase2_prompts.py
│   ├── fase5_export_dataset.py
│   └── fase5_summary.py
├── src/
│   ├── ingestion/index_docs.py
│   ├── cache/semantic_cache.py
│   ├── app/agent.py
│   └── server/api.py
├── evals/
│   ├── agent_provider.py
│   ├── promptfooconfig.yaml
│   ├── redteam.yaml
│   └── datasets/golden_agent.yaml
└── docs/
    ├── arquitetura-cloud.md
    ├── leituras/
    └── fases/
```
