# Building Machine Learning Systems with a Feature Store (O'Reilly, 2025)

- **Papel no laboratório:** Livro de apoio (~15 páginas de núcleo exclusivo, ou ~23 páginas com *Governance*, focado em MCP, A2A, recuperação estruturada vs. documental, fronteira workflow/agente, IR e monitoramento de embeddings)
- **Fases cobertas:** Fases 2 a 5 (recorte dos Caps. 12 a 14)
- **Integração:** seções de prompts, RAG documental, evals e logging genérico foram delegadas a [*AI Engineering*](ai-engineering.md), [*Evals for AI Engineers*](evals-for-ai-engineers.md) e [*Machine Learning Platform Engineering*](machine-learning-platform-engineering.md). Ver [guia consolidado sem sobreposição](README.md).

## Mapa por Fase (Encaixe Prático)

| Fase | Seções (revisado) | Papel ao lado dos outros livros |
| :--- | :--- | :--- |
| **1. Gateway Híbrido** | — | Fica com *AI Engineering* (Caps. 4, 9 e 10 Step 3), *ML Platform Engineering* (13.4) e consulta curta a *Quantization* em *Designing ML Systems* (Cap. 7, pp. 209–211). |
| **2. Langfuse v3 e Prompts** | Cap. 13 (*Governance*, pp. 402–409, seletiva forte) | Apoia taxonomia de tags estruturadas, linhagem e auditoria nos traces, enquanto *ML Platform Engineering* (12.4 e 13.1), *AI Engineering* (Caps. 5 e 10) e *Evals for AI Engineers* (Cap. 3 e início do Cap. 11) conduzem a fase. |
| **3. RAG e Cache (Qdrant)** | Cap. 12 (*Feature Store / Graph DB*, pp. 359–360) e Cap. 14 (*Monitoring Vector Embeddings*, p. 432) | Complemento curto ao núcleo de RAG em *AI Engineering* (Cap. 6 e 10 Steps 1 e 4), cache em *ML Platform Engineering* (13.4) e avaliação de RAG em *Evals for AI Engineers* (Cap. 7). |
| **4. Agente e Guardrails** | Cap. 12 (*MCP e A2A*, pp. 364–369; *Workflows vs. Agents, Domain-Specific IR e Development Process*, pp. 370–372 e 375–376) | Maior contribuição do livro: soma protocolos atuais e disciplina de fronteira workflow/agente ao lado de *AI Engineering* (Caps. 2, 6 e 10 Steps 2 e 5), *ML Platform Engineering* (13.3, opcional) e *Evals for AI Engineers* (Cap. 8). |
| **5. Evals e Red-Teaming** | Consulta pontual ao Cap. 13 (*Evals for Agents*, pp. 397–401) apenas se quiser segunda visão | Conduzida por *Evals for AI Engineers* (Caps. 2, 5, 6 opcional, 9, 11 e 12), *AI Engineering* (Cap. 5 defensivo) e exemplos adversariais em *ML Platform Engineering* (13.2, pp. 426–433). |

## Leitura Obrigatória (Núcleo Exclusivo — ~15 a 23 páginas)

| Lido | Capítulo / Seção | Páginas | Fase | Prioridade | Aplicação prática no `llmops` |
| :---: | :--- | :---: | :---: | :---: | :--- |
| [ ] | **Cap. 12** — *Retrieval with a Feature Store* e *Retrieval with a Graph Database* | 359–360 | 3 e 4 | Obrigatória | Contraste entre índice documental (Qdrant) e recuperação estruturada — fundamenta por que o agente da Fase 4 combina Qdrant com DuckDB read-only sobre Iceberg. |
| [ ] | **Cap. 12** — *Model Context Protocol (MCP)* e *Agent-to-Agent (A2A)* | 364–369 | 4 / Futuro | Obrigatória | Principal ativo exclusivo do livro (ausente nos índices dos outros 3 títulos); prepara terreno para padronização de integrações e agentes futuros. |
| [ ] | **Cap. 12** — *From LLM Workflows to Agents*, *Domain-Specific (Intermediate) Representations* e *A Development Process for Agents* | 370–372; 375–376 | 4 | Obrigatória | Critério prático entre fluxo determinístico e agente autônomo; *Domain-Specific IR* (p. 375) alinha-se à validação Pydantic antes de gerar/executar SQL no DuckDB. |
| [ ] | **Cap. 14** — *Monitoring Vector Embeddings* | 432 | 3 e 4 | Obrigatória | Ponto curto sobre drift de vetores (sem capítulo dedicado nos demais livros) para acompanhar o Qdrant conforme o corpus cresce ou muda. |
| [ ] | **Cap. 13** — *Governance (Schematized Tags, Lineage, Versioning, Audit Logs)* | 402–409 | 2 e 4 | Seletiva forte | Checklist de Engenharia de Dados para tags estruturadas, linhagem e auditoria de traces/fontes no Langfuse v3. |

## Seções Enxutas / Rebaixadas (Para Evitar Sobreposição)

| Lido | Capítulo / Seção | Páginas | Prioridade revisada | Quem assume no lugar |
| :---: | :--- | :---: | :---: | :--- |
| [ ] | **Cap. 1** — *MLOps and LLMOps* | 15–17 | Pular | *AI Engineering* Cap. 1 (35–47) e *ML Platform Engineering* 12.1 (p. 364). |
| [ ] | **Cap. 12** — *From LLMs to Agents, Prompt Management, Prompt Engineering, Context Window* | 342–351 | Consulta rápida / Opcional | *AI Engineering* Cap. 5 (215–234) e *ML Platform Engineering* 13.1 (413–420); passar os olhos só em *From LLMs to Agents* (342–344) se quiser transição rápida. |
| [ ] | **Cap. 12** — *Retrieval with a Document Store* | 356–358 | Diagonal | *AI Engineering* Cap. 6 (253–274); ler apenas a abertura e pular para pp. 359–360. |
| [ ] | **Cap. 12** — *Tools and Function-Calling LLMs* e *Planning* | 361–363; 373 | Complementar (rápida) | *AI Engineering* Cap. 6 (*Tools* 278–280; *Planning* 281–297). |
| [ ] | **Cap. 12** — *Security Challenges* | 374 | Leitura rápida | *AI Engineering* Cap. 5 (235–251) e Cap. 10 (451–455). |
| [ ] | **Cap. 13** — *Evals for Agents* | 397–401 | Consulta rápida / Opcional | *Evals for AI Engineers* Cap. 5 e Cap. 8. |
| [ ] | **Cap. 14** — *Logging and Metrics for Agents (Traces, Error Analysis, Guardrails, Jailbreaking/Injection, LLM Metrics)* | 436–446 | Complementar (rápida) | *Evals for AI Engineers* Caps. 3 e 11; *ML Platform Engineering* 12.4 e 13.3; *AI Engineering* Cap. 5 e Cap. 10 (465–471). |

## Fora do Escopo (Pular Neste Laboratório)

- **Partes I a IV e Cap. 15 inteiro** (exceto *Dirty Dozen*, pp. 467–472, já sugerido no `mlops`): Feature Store, Hopsworks, Flink/Feldera, Ray e recomendação em escala.
- **Cap. 7 (*Tokenizers and Chat Templates*, p. 185) e Cap. 11 (*Batch Inference / Deployments for LLMs*, pp. 318 e 323):** apenas consulta pontual para depurar payload do Ollama no `grimnir` ou inferência batch futura.
- **Cap. 12 (*Agents and Workflows with LlamaIndex*, pp. 352–355; *Agent Deployments in Hopsworks*, p. 377):** acoplados a frameworks/plataformas fora do escopo.
- **Cap. 14 (*Online A/B Testing*, p. 444)** e **Cap. 15 (*Agentic Search for Videos*, pp. 465–466):** fora da trilha atual.
