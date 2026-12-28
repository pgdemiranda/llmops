# Evals for AI Engineers (O'Reilly, 2026)

- **Papel no laboratório:** Livro âncora (Evals e Red-Teaming)
- **Fases cobertas:** Fases 2 a 5

## Mapa por Fase (Ordem Prática de Leitura)

| Ordem | Fase | Capítulos / Seções | Foco no `llmops` |
| :---: | :--- | :--- | :--- |
| 1 | **Fase 2 — Observabilidade e Prompts** | Part II — Cap. 3 (*Error Analysis*) e leitura inicial do Part IV — Cap. 11 (*Data Analysis for Traces*) | Inspecionar traces reais no Langfuse v3 e instrumentar metadados e tags úteis desde o início. |
| 2 | **Fase 3 — RAG Híbrido e Cache Semântico** | Part III — Cap. 7 (*Evaluating Retrieval-Augmented Generation*) | Lido em paralelo a `src/ingestion/index_docs.py` (Qdrant denso + BM25) para definir métricas de recuperação vs. geração. |
| 3 | **Fase 4 — Agente com Tool Calling e Guardrails** | Part III — Cap. 8 (*Evaluating Tool Use and Complex Agents*) | Estruturar logs e saídas testáveis de cada tool call em `src/app/agent.py` (Pydantic, DuckDB read-only e limite de passos). |
| 4 | **Fase 5 — Evals Contínuos e Red-Teaming** | Revisão Cap. 2 (se necessário) + Caps. 5, 9, 11 (análise final), 12 e Cap. 6 (multi-turn, opcional) | Construir `evals/promptfooconfig.yaml`, alimentar `evals/datasets/` via ClickHouse, automatizar via `Makefile`/`systemd timer` e fechar o ciclo Analyze -> Measure -> Improve. |

## Leitura Obrigatória (Núcleo — Fases 2 a 5)

| Lido | Parte / Capítulo | Fase | Prioridade | Aplicação prática no `llmops` |
| :---: | :--- | :---: | :---: | :--- |
| [x] | **Part II — Cap. 3:** *Error Analysis* (pp. 52–68 — [notas](notas-evals-caps-3-11.md)) | 2 e 5 | Obrigatória (máxima) | Centro metodológico: inspecionar traces reais no Langfuse v3/v4 e categorizar modos de falha antes de escrever métricas genéricas ou ajustar prompts às cegas. |
| [ ] | **Part III — Cap. 5:** *Implementing Automated Evaluators* | 5 | Obrigatória (máxima) | Base direta para `evals/promptfooconfig.yaml`, combinando asserts determinísticos em código com avaliadores LLM-as-a-judge calibrados. |
| [ ] | **Part III — Cap. 7:** *Evaluating Retrieval-Augmented Generation* | 3 e 5 | Obrigatória (máxima) | Conecta `src/ingestion/index_docs.py` (Qdrant híbrido denso + BM25) à suíte de avaliação, separando falha de recuperação de falha de geração. |
| [ ] | **Part III — Cap. 8:** *Evaluating Tool Use and Complex Agents* | 4 e 5 | Obrigatória (máxima) | Orienta testes sobre `src/app/agent.py`: escolha de ferramenta, argumentos Pydantic, query DuckDB read-only válida no Iceberg e limite de passos. |
| [ ] | **Part IV — Cap. 9:** *Continuous Integration and Deployment for LLM Agents* | 5 | Obrigatória | Fluxo automatizado do Promptfoo via `Makefile` / `systemd timer` (e futuro CI/CD) como gate de regressão antes de trocar prompt no Langfuse ou modelo no LiteLLM. |
| [x] | **Part IV — Cap. 11:** *Data Analysis for Traces* (pp. 198–204 — [notas](notas-evals-caps-3-11.md)) | 2 e 5 | Obrigatória | Consultar e segmentar traces no ClickHouse do Langfuse (latência, custo, taxa de erro por tipo de consulta) para abastecer `evals/datasets/`. |
| [ ] | **Part IV — Cap. 12:** *Improving LLM Agents* | 4 e 5 | Obrigatória | Fecha o ciclo Analyze -> Measure -> Improve: priorizar onde atuar após os resultados do Promptfoo (prompt, chunking/filtros do Qdrant, tools ou roteamento LiteLLM). |

## Leitura Opcional (Seletiva e Conceitual)

| Lido | Parte / Capítulo | Fase | Prioridade | Aplicação prática no `llmops` |
| :---: | :--- | :---: | :---: | :--- |
| [ ] | **Preface e Part I — Cap. 2:** *LLMs and Evaluation Basics* | 5 | Seletiva (rápida) | Alinhar vocabulário e estrutura (*Foundations -> Analyze -> Measure -> Production*) antes do Cap. 3; parte se sobrepõe ao *AI Engineering* (Caps. 3–4). |
| [ ] | **Part III — Cap. 6:** *Evaluating Multi-Turn Conversations* | 5 / Futuro | Seletiva | Útil caso expanda o Promptfoo além de single-turn para sessões com histórico/memória e simulações multi-turno. |
| [ ] | **Part II — Cap. 4:** *Collaborative Evaluation Practices* | Futuro | Seletiva (adiada) | Não bloqueia o lab solo; útil ao revisar golden datasets com usuários de negócio em projetos em equipe. |
| [ ] | **Part IV — Cap. 10:** *Interfaces for Human Review* | 2 / Futuro | Seletiva (adiada) | O próprio Langfuse v3 já fornece interface de anotação/revisão de traces; ler apenas se desenhar fluxo próprio de revisão humana no futuro. |

## Pode Pular Neste Laboratório

- **Part I — Cap. 1 (*Introduction*):** contextualização introdutória já coberta pelo Cap. 1 de [*AI Engineering*](ai-engineering.md) e pela experiência prévia no `mlops`.
- **Cap. 4 (*Collaborative Evaluation Practices*) e Cap. 10 (*Interfaces for Human Review*):** em espera durante a execução solo no `mimir`.

## Integração Sem Sobreposição na Fase 5

- [*AI Engineering*](ai-engineering.md) (**Caps. 3 e 4; Cap. 5 defensivo**): visão panorâmica de métricas, limitações de AI-as-a-judge, critérios de avaliação e defesa contra prompt injection (base de `evals/redteam.yaml`).
- **Evals for AI Engineers** (**Caps. 3, 5, 7, 8, 9, 11 e 12**): guia de execução prática da Fase 5 — da inspeção de traces no Langfuse até automação de avaliadores de RAG/agentes, análise de dados de traces e iteração contínua.
- [*Machine Learning Platform Engineering*](machine-learning-platform-engineering.md) (**Cap. 13.2, pp. 421–433**): consulta pontual de exemplos de suíte de testes e cenários adversariais.
- [*Building Machine Learning Systems with a Feature Store*](building-ml-systems-with-a-feature-store.md) (**Cap. 13, pp. 397–401; Cap. 14, pp. 438–446**): leitura complementar rápida para contrastar traces, guardrails e evals de agentes.
