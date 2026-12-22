# AI Engineering: Building Applications with Foundation Models (O'Reilly, 2025)

- **Papel no laboratório:** Livro âncora
- **Fases cobertas:** Fases 1 a 5

## Mapa por Fase

| Fase | Capítulos / Seções | Foco no `llmops` |
| :--- | :--- | :--- |
| **Fase 1 — Gateway Híbrido** | Arquitetura de aplicações com foundation models, seleção de modelos e inferência | Roteamento local (`grimnir`) vs. API externa, latência, custos e fallback no LiteLLM Proxy. |
| **Fase 2 — Observabilidade e Prompts** | Prompt engineering e gestão de prompts em produção | Externalização, versionamento de prompts e análise de traces no Langfuse v3. |
| **Fase 3 — RAG Híbrido e Cache Semântico** | RAG, busca híbrida (denso + lexical) e otimização de inferência | Indexação denso + BM25 no Qdrant e cache semântico com medição de hit rate. |
| **Fase 4 — Agente com Tool Calling e Guardrails** | Agentes, tool use, saídas estruturadas e guardrails | Agente FastAPI + Pydantic com limite de passos, ferramentas controladas e bloqueio read-only. |
| **Fase 5 — Evals Contínuos e Red-Teaming** | Metodologia de avaliação, AI-as-a-judge e feedback loops | Golden datasets a partir dos traces e validação automatizada no Promptfoo. |

## Leitura Obrigatória

| Lido | Capítulo / Seção | Páginas | Fase | Prioridade | Aplicação prática no `llmops` |
| :---: | :--- | :---: | :---: | :---: | :--- |
| [ ] | **Cap. 1–2** — *Introduction to Building AI Applications & Understanding Foundation Models* | — | Fase 1 | Obrigatória | Critérios de roteamento entre modelos abertos locais (`grimnir`) e APIs externas. |
| [ ] | **Cap. 3–4** — *Evaluation Methodology & Evaluate AI Systems* | — | Fases 2 e 5 | Obrigatória | Desenho de critérios determinísticos e LLM-as-a-judge no Promptfoo. |
| [ ] | **Cap. 5** — *Prompt Engineering* | — | Fase 2 | Obrigatória | Gestão e versionamento de prompts desacoplados do código no Langfuse. |
| [ ] | **Cap. 6** — *RAG and Agents* | — | Fases 3 e 4 | Obrigatória | Busca híbrida no Qdrant, cache semântico e loops de agentes com tool calling. |
| [ ] | **Cap. 9–10** — *Inference Optimization & AI Engineering Architecture* | — | Fases 1, 3 e 4 | Obrigatória | Gateway único, cache semântico, guardrails e observabilidade de ponta a ponta. |

## Leitura Opcional

| Lido | Capítulo / Seção | Páginas | Fase | Prioridade | Aplicação prática no `llmops` |
| :---: | :--- | :---: | :---: | :---: | :--- |
| [ ] | **Cap. 7–8** — *Finetuning & Dataset Engineering* | — | Futuro | Opcional | Referência conceitual para evolução futura fora do escopo inicial em CPU/16 GB VRAM. |
