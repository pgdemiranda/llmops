# AGENTS.md — llmops

## Objetivo do Projeto
Laboratório prático de LLMOps e AI Engineering em `~/projects/pessoal/llmops`, construindo uma plataforma base reutilizável: gateway LLM híbrido (`mimir` + `grimnir`), observabilidade por traces e gestão de prompts, RAG híbrido com cache semântico, agente com tool calling e guardrails, e suíte automatizada de evals e red-teaming.

Manter a arquitetura genérica e desacoplada de regras de negócio específicas; perfis especialistas (por área ou departamento) só devem ser adicionados se explicitamente solicitados no futuro.

Livros âncora e apoios:
- *AI Engineering: Building Applications with Foundation Models* (O'Reilly, 2025).
- *Evals for AI Engineers* (O'Reilly, 2026).
- *Machine Learning Platform Engineering* (Manning, 2026 — Caps. 12 e 13).
- *Building Machine Learning Systems with a Feature Store* (O'Reilly, 2025 — Caps. 12 a 14, partes de agentes, evals e traces).

## Modo de Trabalho (Projeto de Aprendizado)
- Este é um projeto de aprendizado prático: só criar scripts, realizar ajustes em arquivos ou executar comandos quando o usuário autorizar explicitamente aquela ação.
- Caso contrário, sempre perguntar antes se o usuário prefere receber o código/trecho para digitar e editar manualmente no Vim (nunca sugerir Nano).
- Git sempre manual: nunca executar comandos de escrita no Git (`git init`, `git add`, `git commit`, `git push`, `git tag`).

## Topologia, Ambiente e Restrições de Hardware
- Nó de controle 24/7 (`mimir`):
  - Equipamento: Lenovo ThinkCentre neo 50q Gen 4 (`12LM0006BO`).
  - CPU: Intel Core i3-1215U (6 cores / 8 threads).
  - RAM: 15 GiB (~13 GiB disponíveis em repouso + 7,6 GB zram).
  - Disco: SSD NVMe 238,5 GiB (`nvme0n1`, `SSSTC CL4-8D256-Q79`).
  - SO e acesso: Debian 13 (Trixie), acesso remoto via Tailscale.
- Nó de inferência sob demanda (`grimnir`):
  - Desktop Windows 11 / WSL2 com RTX 5060 Ti (16 GB GDDR7).
  - Serve modelos abertos quantizados via **Ollama**, exposto apenas na interface do Tailscale (`OLLAMA_HOST=<IP_TAILSCALE_GRIMNIR>:11434`).
  - Quando estiver desligado ou indisponível, o LiteLLM deve fazer fallback automático para APIs externas.
- Orçamento de memória adicional do lab no `mimir`: ~2,0 a 4,5 GB em repouso (picos típicos de ~5,0 a 6,0 GB com Langfuse v4 + ClickHouse 25.12 + Qdrant + LiteLLM + app).
- Todo serviço no `docker-compose.yml` deve declarar `deploy.resources.limits.memory` e rotação de logs (`max-size: 10m`, `max-file: 3`).
- Proibido introduzir Kubernetes ou clusters JVM pesados (Kafka, Spark).
- Configurar ClickHouse com logs internos reduzidos e retenção curta de dados (~7 a 14 dias) para proteger o NVMe de 238,5 GiB.

## Reaproveitamento dos Projetos `dataops` e `mlops`
- Reutilizar apenas a infraestrutura compartilhada já existente: `PostgreSQL` e `pgsty/silo` (de `~/projects/pessoal/dataops`) e `Redis` (de `~/projects/pessoal/mlops`). Manter pausados `debezium-server`, gerador OLTP, `Dagster`, `Feast` e `BentoML` durante este lab.
- Caso precise referenciar imagens S3 compatíveis com MinIO, usar `pgsty/silo` e `pgsty/mc` (a distribuição comunitária do MinIO foi arquivada).
- Antes de ajustar `docker-compose.yml` ou `.env.example`, inspecionar `~/projects/pessoal/dataops/docker-compose.yml`, `~/projects/pessoal/dataops/.env.example`, `~/projects/pessoal/mlops/docker-compose.yml` e `~/projects/pessoal/mlops/.env.example` em modo somente leitura para obter nomes reais de redes Docker, containers, portas e endpoints. Nunca supor nomes de rede ou hostnames.
- Usar bancos lógicos isolados (`litellm` e `langfuse`) no PostgreSQL compartilhado e um bucket dedicado (`llmops`) no `pgsty/silo`.
- Ao compartilhar o Redis com o `mlops`, confirmar se exige autenticação e evitar colisão de chaves com o Feast (manter o Feast pausado ou usar prefixo/índice lógico isolado quando suportado).
- Nunca alterar, remover ou derrubar containers, volumes ou dados de `~/projects/pessoal/dataops` ou `~/projects/pessoal/mlops`.

## Stack e Decisões Arquiteturais
- Gateway LLM: **LiteLLM Proxy** (ponto único compatível com OpenAI, chaves virtuais, budgets, rate limit, roteamento `grimnir` -> fallback externo).
- Observabilidade, traces e gestão de prompts: **Langfuse v4** (`langfuse-web`, `langfuse-worker` e `clickhouse` 25.12 com modelo *observations-first* `events_full`/`events_core`, reaproveitando Postgres, Redis DB 1 e bucket `llmops` no `pgsty/silo`).
- Inferência local no `grimnir`: **Ollama** (exposto na API `/v1` via Tailscale).
- Busca híbrida, cache semântico e memória (Fase 3): **Qdrant** (denso + esparso BM25, filtros por metadados).
- Aplicação / agente (Fase 4): **Python + FastAPI** (ou CLI via `uv`), saída estruturada com Pydantic, tool calling controlado e consultas DuckDB read-only no Iceberg do `dataops`.
- Evals e red-teaming (Fase 5): **Promptfoo** em YAML, executado sob demanda via CLI ou `systemd timer` (zero RAM residente em repouso).
- Gerenciamento Python: **`uv`** exclusivamente (nunca `pip install` global).
- Automação local: **`Makefile`** (`up`, `down`, `logs`, `ps`, `stats`, `check-gateway`, `check-grimnir`, `ingest`, `chat`, `eval`, `redteam`).

## Estrutura de Diretórios
```text
llmops/
├── AGENTS.md
├── docker-compose.yml
├── .env.example
├── pyproject.toml
├── Makefile
├── config/
│   ├── litellm_config.yaml
│   └── clickhouse/
│       └── low_footprint.xml
├── src/
│   ├── ingestion/
│   │   └── index_docs.py
│   ├── cache/
│   │   └── semantic_cache.py
│   ├── app/
│   │   └── agent.py
│   └── server/
│       └── api.py
└── evals/
    ├── promptfooconfig.yaml
    ├── redteam.yaml
    └── datasets/
```

## Roteiro Incremental (5 Fases)
Implementar uma fase por vez. Não antecipar código ou serviços de fases futuras sem solicitação explícita.

1. **Gateway Híbrido (`mimir` + `grimnir`):** LiteLLM Proxy + base do Langfuse v4 (`web`, `worker`, `clickhouse` 25.12 com perfil enxuto), bancos `litellm`/`langfuse`, bucket `llmops`, chaves virtuais, teto de custo e fallback automático do `grimnir` (Ollama via Tailscale) para API externa.
2. **Observabilidade e Gestão de Prompts:** validação de traces ponta a ponta (LiteLLM -> Langfuse), externalização e versionamento de prompts no Langfuse e definição de estratégia de retenção/TTL no ClickHouse.
3. **RAG Híbrido e Cache Semântico (Qdrant):** adicionar serviço `qdrant` no Compose, construir `index_docs.py` (denso + esparso BM25 + metadados) e `semantic_cache.py` com medição de taxa de acerto e economia de tokens.
4. **Agente com Tool Calling e Guardrails:** adicionar `agent.py` e `api.py` (FastAPI) com validação Pydantic, retries, limite de passos, consulta híbrida no Qdrant, leitura read-only via DuckDB sobre Iceberg do `dataops` e bloqueio de queries destrutivas.
5. **Evals Contínuos e Red-Teaming (Promptfoo):** golden datasets extraídos dos traces, `promptfooconfig.yaml` (asserts determinísticos + LLM-as-a-judge), `redteam.yaml` (prompt injection e vazamento de prompt) e agendamento opcional via `systemd timer`.

## Padrões de Código e Estilo
- Código minimalista, direto e modular; sem over-engineering nem abstrações especulativas.
- Zero emojis em código, logs, configs, documentação e respostas.
- Sem comentários óbvios ou decorativos; comentar apenas invariantes ou decisões não triviais.
- Usar o módulo padrão `logging` em Python (nível configurável via variável de ambiente), sem `print()` em pipelines ou serviços e sem logs verbosos.
- Usar type hints em funções públicas, schemas e fronteiras de módulo.
- Em scripts e configs, ler credenciais e endpoints de variáveis de ambiente (`.env`), nunca hardcoded.

## Segurança, Segredos e Rede
- Nunca commitar `.env`, chaves de API, chaves virtuais ou credenciais S3/DB. Manter `.env.example` apenas com placeholders.
- Ao gerar senhas para `.env`, usar apenas caracteres alfanuméricos/hex (`openssl rand -hex 16`; para `ENCRYPTION_KEY` do Langfuse, `openssl rand -hex 32`), evitando `@`, `:`, `/`, `?`, `#`, `%` e `$` que quebram URIs ou interpolação no Docker Compose.
- Fazer bind de portas em `127.0.0.1` ou na interface do Tailscale (`BIND_ADDR`), evitando exposição na LAN local.
- Não registrar segredos ou payloads sensíveis desnecessários em logs.

## Guardrails Operacionais
- Nunca executar ações destrutivas (`docker compose down -v`, `docker volume rm`, `docker system prune`, `rm -rf`, `DROP DATABASE`, `git reset --hard`) sem confirmação explícita do usuário.
- Não modificar arquivos fora de `~/projects/pessoal/llmops`, salvo quando explicitamente autorizado.
- Antes de subir ou alterar configs de componentes que evoluem rápido (Langfuse v4, LiteLLM Proxy, Qdrant, Promptfoo), conferir a tag fixada e a documentação oficial correspondente (por exemplo, modo de callback LiteLLM -> Langfuse e variáveis obrigatórias do Langfuse v4).
- Fixar tags específicas de imagem no `docker-compose.yml` após o primeiro pull validado para evitar quebras inesperadas.
- Após alterações de infraestrutura, validar estado real com `docker compose ps`, `docker stats --no-stream` e `df -h`.
- Em caso de falha, reportar o erro exato e corrigir a causa raiz em vez de aplicar contornos silenciosos.
- Nas respostas ao usuário: ser objetivo, sem introduções robóticas, sem resumos redundantes e sem explicar conceitos básicos não solicitados.
