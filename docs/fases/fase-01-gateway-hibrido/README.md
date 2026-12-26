# Fase 1 — Gateway Híbrido (`mimir` + `grimnir`)

[Voltar ao índice principal](../../../README.md) | Fase anterior: Nenhuma | Próxima fase: [Fase 2 — Observabilidade e Gestão de Prompts](../fase-02-observabilidade-prompts/README.md)

## Resumo

Preparação da fundação do laboratório `llmops` no `mimir`, integrando **LiteLLM Proxy** como gateway compatível com OpenAI e a base do **Langfuse v3** (`langfuse-web`, `langfuse-worker` e `clickhouse` com perfil de baixo consumo). A stack reaproveita exclusivamente a infraestrutura compartilhada de `dataops` (`lakehouse-postgres` e `lakehouse-silo`) e `mlops` (`mlops-redis`) pela rede Docker externa `lakehouse-net`, com bancos lógicos isolados (`litellm` e `langfuse`), bucket dedicado (`llmops`) e roteamento híbrido do Ollama no `grimnir` (via Tailscale) com fallback automático para API externa.

> A inspeção real da infraestrutura revelou três invariantes críticas antes do primeiro `up`: `dataops` e `mlops` já compartilham a única rede externa `lakehouse-net` (dispensando uma rede `mlops_ext`), o `lakehouse-postgres` opera com `max_connections=50` (exigindo pool conservador), e o `mlops-redis` não usa senha mas inicia com `allkeys-lru` (exigindo isolamento no DB `/1` e ajuste de política para `noeviction` em runtime para o BullMQ do Langfuse v3).

## Sumário

- [O que foi construído](#o-que-foi-construído)
- [Como cada peça se conecta](#como-cada-peça-se-conecta)
- [Decisões e incidentes](#decisões-e-incidentes)
- [Como reproduzir](#como-reproduzir)
- [Resultados e evidências](#resultados-e-evidências)
- [Leituras relacionadas](#leituras-relacionadas)

## O que foi construído

- **Orquestração Compose da Fase 1:** serviços `silo-init`, `clickhouse`, `langfuse-worker`, `langfuse-web` e `litellm`, todos com `deploy.resources.limits.memory`, rotação de logs (`10m` x `3`) e bind via `${BIND_ADDR:-127.0.0.1}` — [docker-compose.yml](../../../docker-compose.yml)
- **Variáveis de ambiente (placeholders):** mapa sincronizado de infraestrutura real (`lakehouse-net`, `postgres`, `silo`, `redis`) e placeholders de segredos, IP Tailscale e modelos — [.env.example](../../../.env.example)
- **Roteamento híbrido do LiteLLM:** alias `chat-primary` (`ollama_chat` no `grimnir`) com fallback automático para `chat-fallback` (API externa) e callback `langfuse_otel` — [litellm_config.yaml](../../../config/litellm_config.yaml)
- **Perfil enxuto do ClickHouse:** desativação de tabelas de log internas (`query_log`, `trace_log`, `metric_log`, etc.), limite interno de memória (`768 MiB`) e rotação de logs para proteger o NVMe — [low_footprint.xml](../../../config/clickhouse/low_footprint.xml)
- **Scripts idempotentes de provisionamento:** criação de roles/bancos `litellm` e `langfuse` no PostgreSQL e bucket `llmops` no Silo — [infra/postgres/init.sh](../../../infra/postgres/init.sh) e [infra/silo/init.sh](../../../infra/silo/init.sh)
- **Automação local e ambiente Python:** alvos operacionais da Fase 1 e projeto gerenciado com `uv` (Python 3.12) — [Makefile](../../../Makefile) e [pyproject.toml](../../../pyproject.toml)

## Como cada peça se conecta

| Serviço / Componente | Porta / Interface | Limite RAM | Papel na Fase |
| :--- | :--- | :---: | :--- |
| `lakehouse-postgres` (`dataops`) | `postgres:5432` (`lakehouse-net`) | externo | Bancos isolados `litellm` (chaves virtuais/budgets) e `langfuse` (metadados/prompts). |
| `lakehouse-silo` (`dataops`) | `http://silo:9000` (`lakehouse-net`) | externo | Armazenamento S3 de eventos e mídia no bucket `llmops`. |
| `mlops-redis` (`mlops`) | `redis:6379/1` (`lakehouse-net`) | externo | Fila BullMQ e cache do Langfuse v3 (DB `1` isolado do Feast no DB `0`). |
| `llmops-silo-init` | one-shot | `64M` | Garante de forma idempotente a existência do bucket `llmops` no Silo. |
| `llmops-clickhouse` | `clickhouse:8123` / `9000` (`llmops-net`) | `1024M` | Banco OLAP (`24.3.18.7`) para traces, observações e scores do Langfuse v3. |
| `llmops-langfuse-worker` | `3030` interna (`llmops-net`) | `1024M` | Consome filas do Redis, persiste eventos do S3 no ClickHouse (`3.227.1`). |
| `llmops-langfuse-web` | `${BIND_ADDR:-127.0.0.1}:${LANGFUSE_PORT:-3000}` | `1280M` | Interface web, API OTLP (`/api/public/otel`) e bootstrap headless (`3.227.1`). |
| `llmops-litellm` | `${BIND_ADDR:-127.0.0.1}:${LITELLM_PORT:-4000}` | `1024M` | Gateway OpenAI-compatível (`v1.114.2`) com chaves virtuais, fallback e envio OTLP. |

1. Clientes chamam `http://127.0.0.1:4000/v1/chat/completions` autenticando com chave virtual emitida pelo LiteLLM.
2. O LiteLLM roteia `chat-primary` para `ollama_chat/qwen2.5:14b` no `grimnir` (`http://<IP_TAILSCALE_GRIMNIR>:11434`); em falha ou timeout (`45s`, `num_retries: 0`, `allowed_fails: 1`, `cooldown_time: 120`), aciona fallback automático em cascata para `chat-fallback` (`openrouter/nvidia/nemotron-3.5-super-vl:free`) e `chat-fallback-secondary` (`openrouter/google/gemma-4-26b-a4b-it:free`).
3. O LiteLLM envia spans LLM via callback `langfuse_otel` (`LITELLM_OTEL_LANGFUSE_SPAN_SCOPE=llm_only`) para `http://langfuse-web:3000`.
4. O `langfuse-web` grava eventos brutos no bucket `llmops` do `lakehouse-silo` e enfileira jobs no `mlops-redis` (DB `1`); o `langfuse-worker` processa a fila e persiste no `llmops-clickhouse`.

## Decisões e incidentes

- **Rede externa única (`lakehouse-net`):** tanto `dataops` quanto `mlops` já operam sobre `lakehouse-net`. O Compose do `llmops` conecta apenas os serviços necessários à `lakehouse-net` e mantém o ClickHouse isolado na rede interna `llmops-net`, eliminando qualquer `mlops_ext`.
- **Espaço sem aspas no `.env` (`LANGFUSE_INIT_ORG_NAME`):** `LLMOps Lab` sem aspas funcionava no Compose, mas quebrava o `source .env` no [infra/postgres/init.sh](../../../infra/postgres/init.sh). Corrigido com aspas (`LANGFUSE_INIT_ORG_NAME="LLMOps Lab"`).
- **ClickHouse `MergeTreeSettings::sanityCheck` (`Code: 36`):** inicialmente `background_pool_size=2` e `background_merges_mutations_concurrency_ratio=1` geraram capacidade `2`, abaixo do default `20` de `number_of_free_entries_in_pool_to_execute_mutation`. Corrigido em [config/clickhouse/low_footprint.xml](../../../config/clickhouse/low_footprint.xml) ajustando o pool para `4 * 2 = 8`, reduzindo os três limiares de `<merge_tree>` para `2` e habilitando `<console>1</console>` no logger em nível `warning`.
- **Langfuse v3 OOM do heap V8 e `HOSTNAME` do Next.js 16:** com `memory: 768M`, o Node.js limitava o heap V8 automaticamente a ~384 MB, causando OOM nos scripts de inicialização; além disso, sem `HOSTNAME="0.0.0.0"`, o servidor standalone do Next.js 16 escutava apenas no container ID, recusando o healthcheck em `127.0.0.1:3000`. Corrigido com `1280M` + `NODE_OPTIONS=--max-old-space-size=896` no `langfuse-web`, `1024M` + `--max-old-space-size=768` no `langfuse-worker`, `start_period: 60s` e `HOSTNAME: "0.0.0.0"`.
- **Teto de RAM do LiteLLM (`768M` -> `1024M`):** o `llmops-litellm` estabilizou em `~870 MiB` com o Prisma query engine + `gc.freeze`; elevado para `1024M` para evitar OOM sob carga.
- **Cold start de modelos 14B no `grimnir` e velocidade de failover:** o primeiro carregamento de `qwen2.5:14b` (9 GB) na RTX 5060 Ti superou `timeout: 15`, acionando fallback indevido. Ajustado para `timeout: 45` com `num_retries: 0`, `allowed_fails: 1` e `cooldown_time: 120` para tolerar *cold start* e falhar rápido quando o `grimnir` estiver offline.
- **Redis compartilhado sem senha e política BullMQ:** `mlops-redis` não usa `--requirepass` e sobe com `allkeys-lru`. Adotou-se `REDIS_CONNECTION_STRING=redis://redis:6379/1` (isolado do Feast no DB `0`) e `CONFIG SET maxmemory-policy noeviction` em runtime via `make up-core` sem alterar arquivos do `mlops`.
- **Callback OTLP (`langfuse_otel`) e bootstrap headless:** adotado `langfuse_otel` com `LITELLM_OTEL_V2=true` e `LITELLM_OTEL_LANGFUSE_SPAN_SCOPE=llm_only`, além de `LANGFUSE_INIT_*` para provisionar organização, projeto, admin e chaves `pk-lf-...`/`sk-lf-...` no primeiro boot.
- **Teto de conexões do PostgreSQL (`max_connections=50`):** `DATABASE_URL` do Langfuse aplica `?connection_limit=5` e o LiteLLM roda com `--num_workers 1`.

## Como reproduzir

```bash
# 1. Criar .env a partir de .env.example e preencher segredos, IP Tailscale e modelos
cp .env.example .env

# 2. Subir nucleo compartilhado (Postgres, Silo e Redis) e ajustar policy do Redis
make up-core

# 3. Provisionar bancos logicos litellm e langfuse no PostgreSQL
make init-db

# 4. Validar Compose e subir a stack da Fase 1
docker compose config --quiet
make up
make ps
make stats

# 5. Verificar gateway e conectividade com o grimnir
make check-gateway
make check-grimnir
```

## Resultados e evidências

- **Status:** Fase 1 concluída e validada ponta a ponta no `mimir` + `grimnir`.
- **Consumo medido em repouso (`docker stats --no-stream`):**
  - `llmops-clickhouse`: `226,7 MiB / 1 GiB` (22,1%)
  - `llmops-langfuse-worker`: `348,1 MiB / 1 GiB` (34,0%)
  - `llmops-langfuse-web`: `900,7 MiB / 1,25 GiB` (70,4%)
  - `llmops-litellm`: `869,5 MiB / 1 GiB` (84,9%)
  - Total adicional do `llmops`: **~2,29 GiB** (dentro do orçamento de 2,4–4,1 GiB).
- **Disco (`df -h /`):** `/dev/nvme0n1p2` em `38G / 221G` (18% usado, `173G` livres).
- **Health endpoints:**
  - LiteLLM `/health/readiness`: `{"status":"healthy","db":"connected"}`
  - Langfuse `/api/public/health`: `{"status":"OK","version":"3.227.1"}`
  - `make check-grimnir`: `200 OK` via Tailscale listando `qwen2.5:14b`, `llama3.1:8b` e `qwen3:14b`.
- **Chave virtual + roteamento híbrido + fallback:**
  - Chave virtual `lab-dev` gerada via `/key/generate` com `max_budget: 1.0`, `budget_duration: "30d"`, `rpm_limit: 20` e `tpm_limit: 40000`.
  - Com `grimnir` ligado: `chat-primary` respondeu localmente via `qwen2.5:14b` (`"model": "chat-primary"`, `"finish_reason": "stop"`).
  - Com Ollama parado no `grimnir`: a mesma requisição para `chat-primary` acionou fallback automático para `nvidia/nemotron-3.5-super-vl:free` no OpenRouter (`"finish_reason": "stop"`, `"cost": 0`).

## Leituras relacionadas

- [AI Engineering (O'Reilly, 2025)](../../leituras/ai-engineering.md) — arquitetura de aplicações com modelos fundacionais, roteamento e latência.
- [Machine Learning Platform Engineering (Manning, 2026)](../../leituras/machine-learning-platform-engineering.md) — Caps. 12 e 13 (plataforma para LLMs e gateway).
