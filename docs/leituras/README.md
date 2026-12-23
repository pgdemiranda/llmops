# Guia Consolidado de Leituras (`llmops`)

Mapa integrado dos 4 livros de referência do laboratório, organizado por fase e sem sobreposição de conteúdo.

- **Âncora principal (arquitetura, RAG, agentes, inferência, segurança):** [*AI Engineering: Building Applications with Foundation Models* (O'Reilly, 2025)](ai-engineering.md)
- **Âncora de avaliação (traces, error analysis, evals automatizados):** [*Evals for AI Engineers* (O'Reilly, 2026)](evals-for-ai-engineers.md)
- **Apoio (plataforma LLM e testes adversariais):** [*Machine Learning Platform Engineering* (Manning, 2026 — Caps. 12 e 13)](machine-learning-platform-engineering.md)
- **Apoio (agentes, traces e guardrails):** [*Building Machine Learning Systems with a Feature Store* (O'Reilly, 2025 — Caps. 12 a 14)](building-ml-systems-with-a-feature-store.md)

## Ordem Prática de Leitura por Fase

| Fase | *AI Engineering* (revisado) | *Evals for AI Engineers* | Livros de apoio (consulta direcionada) |
| :--- | :--- | :--- | :--- |
| **1. Gateway Híbrido (`mimir` + `grimnir`)** | Cap. 1 (35–47, rápida), Cap. 4 (177–190), Cap. 7 (322–331, opcional), Cap. 9 (412–418), Cap. 10 (Step 3, 456–459) | — | *ML Platform Engineering* — 13.4 (pp. 442–445 e 451) + 12.1 (p. 364, rápida); *Designing ML Systems* — Cap. 7 (*Quantization*, pp. 209–211, consulta curta) |
| **2. Langfuse v3 e Gestão de Prompts** | Cap. 5 (215–234), Cap. 10 (465–471; User Feedback 474–491 opcional) | Cap. 3 (*Error Analysis*) e início do Cap. 11 (*Data Analysis for Traces*) | *ML Platform Engineering* — 12.4 (pp. 399–408) e 13.1 (pp. 413–420); *Feature Store* — Cap. 13 (*Governance*, pp. 402–409, seletiva forte) |
| **3. RAG Híbrido e Cache Semântico (Qdrant)** | Cap. 3 (134–135, rápida), Cap. 6 (RAG, 253–274), Cap. 7 (316–318), Cap. 8 (396–401), Cap. 10 (Step 1, 450; Step 4, 460–462) | Cap. 7 (*Evaluating Retrieval-Augmented Generation*) | *ML Platform Engineering* — 13.4 (Caching pp. 446–448; Prompt opt. pp. 449–450); *Feature Store* — Cap. 12 (pp. 359–360) e Cap. 14 (*Vector Embeddings*, p. 432) |
| **4. Agente, Tools e Guardrails** | Cap. 2 (99–104), Cap. 6 (Agents, 275–297; 300–304), Cap. 10 (Step 2, 451–455; Step 5, 463–464) | Cap. 8 (*Evaluating Tool Use and Complex Agents*) | *Feature Store* — Cap. 12 (MCP/A2A pp. 364–369; Workflows/IR/Dev Process pp. 370–372 e 375–376); *ML Platform Engineering* — 13.3 (pp. 434–441, opcional) |
| **5. Evals Contínuos e Red-Teaming (Promptfoo)** | Cap. 5 (*Defensive*, 235–251) + consulta rápida a Cap. 3 (141–147) e Cap. 8 (368–376) | Cap. 2 (rápida), Cap. 5, Cap. 9, Cap. 11 (análise final), Cap. 12 e Cap. 6 (multi-turn, opcional) | *ML Platform Engineering* — 13.2 (pp. 426–433, rápida); *Feature Store* — Cap. 13 (pp. 397–401, consulta pontual) |

## Regra Anti-Sobreposição

- **Avaliação e ciclo de evals:** seguir *Evals for AI Engineers* como guia prático principal (Caps. 3, 5, 7, 8, 9, 11 e 12) e usar os Caps. 3–4 de *AI Engineering* apenas para consulta rápida de vieses de AI-as-a-judge (pp. 141–147) e critérios de custo/latência (pp. 177–178).
- **Hands-on Langfuse e otimização de custo/cache:** seguir *ML Platform Engineering* 12.4 (pp. 399–408), 13.1 (pp. 413–420) e 13.4 (pp. 442–451).
- **Protocolos de agentes (MCP/A2A), IR, recuperação estruturada e drift de vetores:** seguir *Building ML Systems with a Feature Store* Cap. 12 (pp. 359–360, 364–372, 375–376), Cap. 13 (*Governance*, pp. 402–409) e Cap. 14 (p. 432).
- **Segurança e red-teaming (`evals/redteam.yaml`):** seguir *AI Engineering* Cap. 5 (*Defensive Prompt Engineering*, pp. 235–251) complementado pelos exemplos adversariais de *ML Platform Engineering* 13.2 (pp. 426–433).
