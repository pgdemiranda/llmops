# Machine Learning Platform Engineering (Manning, 2026)

- **Papel no laboratório:** Livro de apoio (~30 páginas de núcleo prático voltado à stack real: Langfuse e otimização de custos/cache)
- **Fases cobertas:** Fases 1 a 5 (recorte dos Caps. 12 e 13)
- **Integração:** seções conceituais, RAG acoplado ao Gemini e framework genérico de evals foram enxugados em favor de [*AI Engineering*](ai-engineering.md) e [*Evals for AI Engineers*](evals-for-ai-engineers.md). Ver [guia consolidado sem sobreposição](README.md).

## Mapa por Fase (Encaixe Prático)

| Fase | Seções (revisado) | Papel ao lado dos livros âncoras |
| :--- | :--- | :--- |
| **1. Gateway Híbrido** | 13.4 (*economics, model selection, cost monitoring*, pp. 442–445 e 451) + 12.1 (p. 364, rápida) | Soma visão operacional de custo/orçamento ao roteamento e métricas de inferência de *AI Engineering* (Cap. 4, 9 e 10 Step 3). |
| **2. Langfuse v3 e Prompts** | 12.4 (pp. 399–408) e 13.1 (pp. 413–420) | Guia hands-on de Langfuse, enquanto *AI Engineering* (Caps. 5 e 10) e *Evals for AI Engineers* (Cap. 3 e início do Cap. 11) dão a metodologia de prompts e análise de traces. |
| **3. RAG e Cache (Qdrant)** | 13.4 (*Caching strategies*, pp. 446–448; *Prompt optimization*, pp. 449–450) | Complemento rápido de cache ao bloco de RAG/cache de *AI Engineering* (Cap. 6 e 10 Steps 1 e 4) e ao Cap. 7 de *Evals for AI Engineers*. |
| **4. Agente e Guardrails** | 13.3 (pp. 434–441, opcional/complementar) | Apoio de implementação ao lado de *AI Engineering* (Caps. 2, 6 e 10 Steps 2 e 5), [*Building ML Systems with a Feature Store*](building-ml-systems-with-a-feature-store.md) (Cap. 12: MCP/A2A) e Cap. 8 de *Evals for AI Engineers*. |
| **5. Evals e Red-Teaming** | 13.2 (*Safety and adversarial testing*, pp. 426–433, rápida) | Consulta de cenários de teste para `evals/redteam.yaml`, deixando o núcleo da fase para *Evals for AI Engineers* (Caps. 5, 9, 11 e 12) e *AI Engineering* (Cap. 5 defensivo). |

## Leitura Obrigatória (Diferencial Prático — ~30 páginas)

| Lido | Seção | Páginas | Fase | Prioridade | Aplicação prática no `llmops` |
| :---: | :--- | :---: | :---: | :---: | :--- |
| [x] | **12.4** — *Observability for LLM applications (Set up Langfuse via Docker, Integrating Langfuse, Enhanced observability, Beyond traditional metrics)* ([notas](notas-mlpe-12-4-13-1.md)) | 399–408 | 1 e 2 | Obrigatória | Único livro do conjunto com integração passo a passo do Langfuse (conferir variáveis de ambiente e SDK na doc oficial do Langfuse v3/v4, pois o Docker diverge da v2). |
| [x] | **13.1** — *Prompt engineering: Code for the generative AI era (Langfuse prompt management for DakkaBot e for production)* ([notas](notas-mlpe-12-4-13-1.md)) | 413–420 (410–412 na diagonal) | 2 | Obrigatória | Guia prático de externalização e versionamento de prompts no registry do Langfuse (abertura pp. 410–412 sobrepõe parcialmente *AI Engineering* Cap. 5, pp. 233–234). |
| [ ] | **13.4** — *Cost optimization strategies (economics, model selection, caching, prompt optimization, cost monitoring)* | 442–451 | 1 e 3 | Obrigatória | Complementa *AI Engineering* Cap. 4 (177–190) e Cap. 10 (456–462) com foco operacional para LiteLLM Proxy (budgets, roteamento `grimnir` vs. fallback) e cache semântico no Qdrant (`semantic_cache.py`). |

## Seções Enxutas / Rebaixadas (Para Evitar Sobreposição)

| Lido | Seção | Páginas | Prioridade revisada | Quem assume no lugar |
| :---: | :--- | :---: | :---: | :--- |
| [ ] | **12.1** — *LLMOps: New challenges, familiar principles* | 360–372 | Seletiva (rápida) | *AI Engineering* Cap. 1 (35–47) e Cap. 10 (449–464); olhar apenas *Extending our ML platform for LLMs* (p. 364) como ponte com o `mlops`. |
| [ ] | **12.2** — *Building DataKrypt's DakkaBot: A simple RAG architecture* | 373–386 | Opcional (diagonal) | *AI Engineering* Cap. 6 (253–274) é agnóstico a provedor; olhar rápido só para entender as classes que reaparecem em 12.4. |
| [ ] | **13.2** — *Evaluation framework for LLM responses* | 421–425 | Consulta rápida / Opcional | Substituído por *Evals for AI Engineers* (Caps. 3, 5, 7, 8, 9, 11 e 12). |
| [ ] | **13.2** — *Safety and adversarial testing* | 426–433 | Complementar (rápida) | Base conceitual em *AI Engineering* Cap. 5 (235–251); usar pp. 426–433 para exemplos práticos em `evals/redteam.yaml`. |
| [ ] | **13.3** — *Governance and safety in production (Implementing safety guardrails)* | 434–441 | Seletiva (complementar) | Arquitetura geral em *AI Engineering* Cap. 10 (451–455); ler 13.3 se quiser exemplos extras de guardrails de entrada/saída em `src/app/agent.py`. |
| [ ] | **13.4** — *From traditional ML to LLMOps* | 451–453 | Leitura rápida | Fechamento conceitual curto como ponte em relação ao laboratório de `mlops`. |

## Fora do Escopo (Pular Neste Laboratório)

- **Partes 1 a 3 (pp. 1–356):** já filtradas e encerradas no laboratório de `mlops` (Kubernetes, Kubeflow, YOLO, BentoML, Feast).
- **12.3 — *Giving DakkaBot a UI* (pp. 387–398):** fora do escopo de API FastAPI / CLI + interface nativa do Langfuse.
- **Apêndices A e B (pp. 454–473):** setup de Kubernetes e básico de YAML.
