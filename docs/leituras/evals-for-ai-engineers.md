# Evals for AI Engineers (O'Reilly, 2026)

- **Papel no laboratório:** Livro âncora (Evals e Red-Teaming)
- **Fases cobertas:** Fases 2, 4 e 5

## Mapa por Fase

| Fase | Capítulos / Seções | Foco no `llmops` |
| :--- | :--- | :--- |
| **Fase 2 — Observabilidade e Prompts** | Análise de erros e instrumentação de traces | Estruturação de traces no Langfuse para inspecionar falhas reais e extrair casos de teste. |
| **Fase 4 — Agente com Tool Calling e Guardrails** | Avaliação de ferramentas, saídas estruturadas e guardrails | Contratos Pydantic, validação de uso correto de tools e bloqueio de ações destrutivas. |
| **Fase 5 — Evals Contínuos e Red-Teaming** | Datasets de avaliação, asserts determinísticos, LLM-as-a-judge e red-teaming | Construção de `evals/promptfooconfig.yaml`, `evals/redteam.yaml` e golden datasets. |

## Leitura Obrigatória

| Lido | Capítulo / Seção | Páginas | Fase | Prioridade | Aplicação prática no `llmops` |
| :---: | :--- | :---: | :---: | :---: | :--- |
| [ ] | **Fundamentos de Error Analysis e Traces** | — | Fase 2 | Obrigatória | Rotular traces reais do Langfuse para derivar taxonomia de falhas. |
| [ ] | **Asserts Determinísticos vs. LLM-as-a-Judge** | — | Fase 5 | Obrigatória | Calibrar juízes no Promptfoo combinando regras determinísticas e rubricas claras. |
| [ ] | **Avaliação de RAG, Agentes e Red-Teaming** | — | Fases 4 e 5 | Obrigatória | Validar fidelidade de recuperação, seleção de tools e resistência a prompt injection. |
