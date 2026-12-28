# Fase 2 — Observabilidade e Gestão de Prompts

[Voltar ao índice principal](../../../README.md) | Fase anterior: [Fase 1 — Gateway Híbrido](../fase-01-gateway-hibrido/README.md) | Próxima fase: [Fase 3 — RAG Híbrido e Cache Semântico](../fase-03-rag-cache-semantico/README.md)

## Resumo

Validação ponta a ponta da observabilidade no **Langfuse v4 (`4.105.0`) + ClickHouse `25.12.11.4`** com o modelo *observations-first* (`events_full` / `events_core`), externalização e versionamento de prompts com labels (`production` / `staging`) consumidos pelo SDK Python (`langfuse==5.3.0` via `uv`) e proteção do NVMe de 238,5 GiB com política de retenção dupla de 14 dias (TTL nativo no ClickHouse + regra ILM no Pigsty Silo).

> Dois aprendizados práticos definiram a fase: no `LITELLM_OTEL_V2=true`, a convenção OpenTelemetry GenAI oculta `Input` e `Output` por padrão até habilitar `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=span_only`; e a inspeção SQL direta em `events_core FINAL` provou na hora tanto o efeito de *cold start* na cauda P95 (`36,04s` vs. `~5,2s` quente) quanto o truncamento do 3º bullet por `max_tokens: 180` (`finish_reason: "length"`).

## Sumário

- [O que foi construído](#o-que-foi-construído)
- [Como cada peça se conecta](#como-cada-peça-se-conecta)
- [Decisões e incidentes](#decisões-e-incidentes)
- [Como reproduzir](#como-reproduzir)
- [Resultados e evidências](#resultados-e-evidências)
- [Leituras relacionadas](#leituras-relacionadas)

## O que foi construído

- **Migração para Langfuse v4 + ClickHouse 25.12 e captura de conteúdo OTel:** atualização das imagens fixadas (`langfuse:4.105.0`, `langfuse-worker:4.105.0`, `clickhouse-server:25.12.11.4`), ajuste de tetos de memória e adição de `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT: span_only` — [docker-compose.yml](../../../docker-compose.yml), [config/clickhouse/low_footprint.xml](../../../config/clickhouse/low_footprint.xml) e [.env.example](../../../.env.example)
- **Cliente Python de prompts versionados:** busca `assistant-explainer` por label (`production` / `staging`) com fallback seguro, compila variáveis (`{{conceito}}`, `{{contexto}}`), chama o LiteLLM Proxy via `LITELLM_VIRTUAL_KEY` e vincula a versão do prompt ao trace no Langfuse v4 — [scripts/fase2_prompts.py](../../../scripts/fase2_prompts.py) e [pyproject.toml](../../../pyproject.toml)
- **Política de retenção dupla (14 dias):** script idempotente de TTL para `events_full`, `events_core` e `scores` no ClickHouse + regra ILM de expiração no prefixo `events/` do bucket `llmops` no Pigsty Silo — [infra/clickhouse/apply_ttl.sh](../../../infra/clickhouse/apply_ttl.sh), [infra/silo/init.sh](../../../infra/silo/init.sh) e [Makefile](../../../Makefile)

## Como cada peça se conecta

| Serviço / Componente | Interface / Escopo | Papel na Fase |
| :--- | :--- | :--- |
| `scripts/fase2_prompts.py` (`langfuse-sdk`) | `http://127.0.0.1:3000` e `:4000/v1` | Busca prompts versionados por label, vincula `prompt_name`/`prompt_version` à geração e envia para o gateway. |
| `llmops-litellm` (`v1.114.2`) | `langfuse_otel` (`OTel v2`, `llm_only`) | Autentica via `LITELLM_VIRTUAL_KEY`, roteia (`grimnir` -> OpenRouter) e envia spans LLM com Input/Output para o Langfuse. |
| `llmops-langfuse-web` (`4.105.0`) | `/api/public/otel` + UI `:3000` | Recebe spans OTLP, grava payloads brutos no Silo (`events/`), enfileira jobs no Redis DB `1` e serve Prompt Management. |
| `lakehouse-silo` (`pgsty/silo`) | `s3://llmops/events/` (ILM 14d) | Armazena eventos brutos e expira objetos com mais de 14 dias via regra ILM. |
| `mlops-redis` (`DB 1`, `noeviction`) | `redis://redis:6379/1` | Fila BullMQ assíncrona entre `langfuse-web` e `langfuse-worker`, isolada do Feast (DB `0`). |
| `llmops-langfuse-worker` (`4.105.0`) | `3030` interna | Processa a fila, lê os payloads no Silo e grava em lote no ClickHouse 25.12. |
| `llmops-clickhouse` (`25.12.11.4`) | `events_full`, `events_core`, `scores` (TTL 14d) | Armazena observações desnormalizadas (OBT) com compressão `ZSTD(3)`, índices full-text e expiração automática em 14 dias. |

1. O script busca a versão apontada pela label (`production` ou `staging`) no PostgreSQL do Langfuse e compila as variáveis do template.
2. A chamada segue para o LiteLLM Proxy (`chat-primary` no `grimnir` ou fallback no OpenRouter) usando `LITELLM_VIRTUAL_KEY`.
3. O LiteLLM envia o span de gateway (`scope_name = litellm`) e o SDK envia o span de aplicação vinculado ao prompt (`scope_name = langfuse-sdk`), ambos agrupados por `session_id` e `user_id` em `events_full` / `events_core`.
4. Consultas SQL diretas sobre `events_core FINAL` segmentam latência, erros, tokens e versões de prompt sem JOINs; após 14 dias, tanto ClickHouse (TTL) quanto Silo (ILM) expiram os dados antigos automaticamente.

## Decisões e incidentes

- **Upgrade limpo para Langfuse v4 (`4.105.0`) + ClickHouse `25.12.11.4`:** feito no início da Fase 2 via *clean slate* cirúrgico (apenas volumes do ClickHouse, banco `langfuse` e Redis DB `1`, preservando `litellm`, `dataops` e `mlops`). Além de trazer o modelo OBT *observations-first* (`events_full`/`events_core`) e OTel nativo, o consumo em repouso caiu de `~2,24 GiB` (v3) para `~2,01–2,27 GiB` (v4).
- **Input/Output vazios (`—No value`) no `LITELLM_OTEL_V2=true`:** a especificação OpenTelemetry GenAI omite conteúdo de mensagens por padrão por privacidade. Corrigido adicionando `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT: span_only` no serviço `litellm`.
- **Diferença entre `gateway-*` e `prompt-*` (Cost e TTFT):** o LiteLLM preenche `cost_details: {"total": 0}` e `completion_start_time` automaticamente, mas não vincula `prompt_name`/`prompt_version` via `langfuse_otel`; o SDK Python vincula `assistant-explainer (v1)/(v2)` nativamente (e só registra TTFT real menor que a latência total quando se usa `stream=True`).
- **Truncamento por `max_tokens` observado em `v2`:** a `v2` (3 bullets) consumiu `~240` tokens/chamada (`+45%` sobre a `v1`), fazendo uma das execuções bater no limite `max_tokens: 180` (`finish_reason: "length"`) e omitir o 3º bullet — caso real de *Error Analysis* que servirá de assert determinístico na Fase 5.
- **ClickHouse 25.12 `Code: 344` ao aplicar TTL em `events_full`:** `ALTER TABLE events_full MODIFY TTL` exigiu `SET enable_full_text_index = 1;` na sessão porque `events_full` declara índices `TYPE text(tokenizer = splitByNonAlpha)`. Incorporado em [infra/clickhouse/apply_ttl.sh](../../../infra/clickhouse/apply_ttl.sh).
- **Idempotência sem `grep` no `pgsty/mc:latest`:** a imagem mínima `pgsty/mc` não inclui `grep`, o que duplicou a regra ILM na primeira validação. Substituído por `case` nativo do `/bin/sh` em [infra/silo/init.sh](../../../infra/silo/init.sh), mantendo exatamente 1 regra `events/` (14 dias) após execuções repetidas.

## Como reproduzir

```bash
# 1. Subir nucleo compartilhado e stack llmops (Langfuse v4 + ClickHouse 25.12)
make up-core
make up
make ps
make check-gateway
make check-grimnir

# 2. Aplicar e verificar retencao de 14 dias (ClickHouse TTL + Silo ILM)
make apply-ttl
docker compose run --rm silo-init

# 3. Executar prompts versionados (production vs. staging) sem alterar codigo
uv run python scripts/fase2_prompts.py --label production
uv run python scripts/fase2_prompts.py --label staging

# 4. Consultar agregacao de Error Analysis direto no ClickHouse (events_core FINAL)
docker exec llmops-clickhouse sh -c 'clickhouse-client \
  --user="$CLICKHOUSE_USER" \
  --password="$CLICKHOUSE_PASSWORD" \
  --query="SELECT scope_name, provided_model_name AS model, prompt_name, prompt_version, count() AS calls, countIf(level = '\''ERROR'\'') AS errors, round(avg(dateDiff('\''millisecond'\'', start_time, end_time)) / 1000.0, 2) AS avg_s, round(quantile(0.95)(dateDiff('\''millisecond'\'', start_time, end_time)) / 1000.0, 2) AS p95_s, sum(usage_details['\''total'\'']) AS total_tokens FROM events_core FINAL WHERE is_deleted = 0 GROUP BY scope_name, model, prompt_name, prompt_version ORDER BY calls DESC FORMAT PrettyCompact"'
```

## Resultados e evidências

- **Consumo medido após a Fase 2 (`docker stats --no-stream` + `df -h /`):**
  - `llmops-litellm`: `891,8 MiB / 1 GiB` (87,1%)
  - `llmops-langfuse-web` (`4.105.0`): `533,1 MiB / 1,5 GiB` (34,7%)
  - `llmops-clickhouse` (`25.12.11.4`): `512,3 MiB / 2 GiB` (25,0%)
  - `llmops-langfuse-worker` (`4.105.0`): `384,2 MiB / 1,25 GiB` (30,0%)
  - Total `llmops`: **~2,27 GiB** | Disco `/dev/nvme0n1p2`: `41G / 221G` (20%, `169G` livres).
- **Tabela ClickHouse (`events_core FINAL`, 13 observações):**
  - `litellm / chat-primary`: `7` calls, `1` error (timeout cold start `45,01s`), `avg_s=12.04`, `p95_s=36.04`, `1039` tokens.
  - `langfuse-sdk / assistant-explainer v2`: `3` calls, `0` errors, `avg_s=5.23`, `p95_s=7.35`, `719` tokens (`~240` tokens/call).
  - `litellm / chat-fallback`: `2` calls, `0` errors, `avg_s=2.87`, `p95_s=3.75`, `384` tokens.
  - `langfuse-sdk / assistant-explainer v1`: `1` call, `0` errors, `avg_s=5.95`, `p95_s=5.95`, `166` tokens.
- **Promoção de prompt sem código:** label `production` movida de `v1` (2 frases) para `v2` (3 bullets) na UI do Langfuse; a execução seguinte de `--label production` adotou `version=2` imediatamente.
- **Retenção validada:** TTL de 14 dias ativo em `events_full`, `events_core` e `scores` + 1 regra ILM idempotente (`PREFIX=events/`, `DAYS TO EXPIRE=14`, `STATUS=Enabled`) no bucket `llmops`.

## Leituras relacionadas

- [AI Engineering (O'Reilly, 2025)](../../leituras/ai-engineering.md) — Cap. 5 (pp. 215–234, organização/versionamento de prompts) e Cap. 10 (pp. 465–471, observabilidade).
- [Evals for AI Engineers (O'Reilly, 2026)](../../leituras/evals-for-ai-engineers.md) — Cap. 3 (*Error Analysis*) e início do Cap. 11 (*Data Analysis for Traces*).
- [Machine Learning Platform Engineering (Manning, 2026)](../../leituras/machine-learning-platform-engineering.md) — Seções `12.4` (pp. 399–408) e `13.1` (pp. 413–420, Langfuse hands-on).
- [Building ML Systems with a Feature Store (O'Reilly, 2025)](../../leituras/building-ml-systems-with-a-feature-store.md) — Cap. 13 (*Governance*, pp. 402–409, tags estruturadas e auditoria).
