# AI Engineering: Building Applications with Foundation Models (O'Reilly, 2025)

- **Papel no laboratório:** Livro âncora (inferência, seleção de modelo, prompt engineering defensivo, RAG, agentes, roteamento, cache, guardrails e observabilidade)
- **Fases cobertas:** Fases 1 a 5
- **Integração:** seções de metodologia e pipeline de avaliação (Caps. 3, 4 e trecho do Cap. 6) foram enxugadas para evitar sobreposição com [*Evals for AI Engineers*](evals-for-ai-engineers.md). Ver [guia consolidado sem sobreposição](README.md).

## Mapa por Fase

| Fase | Capítulos / Seções (revisado) | Foco no `llmops` |
| :--- | :--- | :--- |
| **Fase 1 — Gateway Híbrido** | Cap. 1 (35–47, rápida), Cap. 4 (177–190), Cap. 7 (322–331, opcional), Cap. 9 (412–418) e Cap. 10 (Step 3, 456–459) | Critérios de roteamento `grimnir` (Ollama) vs. fallback externo no LiteLLM, custo, latência, TTFT e dimensionamento de VRAM (16 GB). |
| **Fase 2 — Observabilidade e Prompts** | Cap. 5 (215–234) e Cap. 10 (465–471; User Feedback 474–491 opcional) | Organização/versionamento de prompts fora do código e sinais de observabilidade no Langfuse v3. |
| **Fase 3 — RAG Híbrido e Cache Semântico** | Cap. 3 (134–135, rápida), Cap. 6 (RAG, 253–274), Cap. 7 (316–318), Cap. 8 (396–401) e Cap. 10 (Step 1, 450; Step 4, 460–462) | Chunking, busca híbrida (denso + BM25), metadados em `src/ingestion/index_docs.py` e cache semântico em `src/cache/semantic_cache.py`. |
| **Fase 4 — Agente com Tool Calling e Guardrails** | Cap. 2 (99–104), Cap. 6 (Agents, 275–297; 300–304) e Cap. 10 (Step 2, 451–455; Step 5, 463–464) | Saídas estruturadas (Pydantic), loop controlado, ferramentas (Qdrant + DuckDB/Iceberg) e guardrails em `src/app/agent.py`. |
| **Fase 5 — Evals Contínuos e Red-Teaming** | Cap. 5 (Defensive, 235–251) + consulta rápida a Cap. 3 (141–147) e Cap. 8 (368–376) | Principal referência para `evals/redteam.yaml` (jailbreaking, prompt injection, extração de instruções) e checklist de vieses de AI-as-a-judge. |

## Leitura Obrigatória

| Lido | Capítulo / Seção | Páginas | Fase | Prioridade | Aplicação prática no `llmops` |
| :---: | :--- | :---: | :---: | :---: | :--- |
| [ ] | **Cap. 2** — *Structured Outputs* | 99–104 | 4 | Obrigatória | Saída estruturada com Pydantic e tool calling confiável em `src/app/agent.py`. |
| [x] | **Cap. 4** — *Cost and Latency* e *Model Selection (Workflow, Build vs. Buy)* | 177–190 | 1 | Obrigatória | Regras de roteamento entre Ollama (`grimnir`) e fallback externo no LiteLLM. |
| [x] | **Cap. 5** — *System/User Prompt, Context Length, Best Practices e Organize/Version Prompts* ([notas](notas-ai-engineering-caps-5-10.md)) | 215–234 | 2 | Obrigatória | Organização e versionamento de prompts fora do código no Langfuse v3/v4. |
| [ ] | **Cap. 5** — *Defensive Prompt Engineering* | 235–251 | 4 e 5 | Obrigatória (máxima) | Principal base para `evals/redteam.yaml` (jailbreaking, prompt injection, extração de instruções e defesas). |
| [ ] | **Cap. 6** — *RAG* (inteiro) | 253–274 | 3 | Obrigatória | Fundamento de `src/ingestion/index_docs.py` no Qdrant (chunking, busca híbrida densa + BM25, otimização e metadados). |
| [ ] | **Cap. 6** — *Agents (Overview, Tools, Planning, Memory)* | 275–297; 300–304 | 4 | Obrigatória | Arquitetura de `src/app/agent.py`: loop controlado, ferramentas (Qdrant + DuckDB/Iceberg) e memória. |
| [x] | **Cap. 9** — *Inference Performance Metrics* | 412–418 | 1 | Obrigatória | Métricas de inferência (latência, throughput, TTFT) para leitura dos painéis do LiteLLM e Langfuse. |
| [x] | **Cap. 10** — *AI Engineering Architecture (Steps 3 e 4: Router/Gateway e Cache)* | 456–462 | 1 e 3 | Obrigatória | Gateway/roteamento de modelos (`litellm_config.yaml`) e cache semântico (`semantic_cache.py`). |
| [ ] | **Cap. 10** — *AI Engineering Architecture (Steps 1, 2 e 5: Contexto, Guardrails e Padrões de Agente)* | 449–455; 463–464 | 3 e 4 | Obrigatória | Visão unificada de contexto, guardrails e padrões de agente. |
| [x] | **Cap. 10** — *Monitoring and Observability* ([notas](notas-ai-engineering-caps-5-10.md)) | 465–471 | 2 | Obrigatória | Sinais e traces a acompanhar no Langfuse v3/v4 além de códigos HTTP. |

## Seções Enxutas (Delegadas ao *Evals for AI Engineers*)

| Seção do *AI Engineering* | Páginas | Prioridade revisada | Quem assume no [*Evals for AI Engineers*](evals-for-ai-engineers.md) |
| :--- | :---: | :---: | :--- |
| **Cap. 3** — *Exact Evaluation (Functional Correctness, Similarity Measurements)* | 125–133 | Consulta rápida | Cap. 5 (*Implementing Automated Evaluators*) cobre asserts determinísticos em código com foco prático. |
| **Cap. 3** — *AI as a Judge (Why, How, Limitations, What Models)* | 136–147 | Complementar (rápida) | Cap. 5 cuida da implementação/calibração; ler aqui apenas *Limitations* (141–144) e *What Models Can Act as Judges?* (145–147) como checklist de vieses. |
| **Cap. 4** — *Evaluation Criteria (Domain, Generation, Instruction-Following)* (lido) | 160–176 | Consulta rápida | Cap. 3 (*Error Analysis*) substitui critérios genéricos por falhas reais dos traces (manter *Cost and Latency*, 177–178, obrigatória). |
| **Cap. 4** — *Design Your Evaluation Pipeline (Steps 1–3)* | 200–208 | Opcional (diagonal) | Caps. 3, 5, 7, 8, 9, 11 e 12 cobrem o ciclo de evals por componente com maior profundidade. |
| **Cap. 6** — *Agent Failure Modes and Evaluation* | 298–299 | Leitura rápida (panorama) | Cap. 8 (*Evaluating Tool Use and Complex Agents*) aprofunda o teste de ferramentas e agentes complexos. |
| **Cap. 3** — *Challenges of Evaluating Foundation Models* e *Comparative Evaluation* | 114–117; 148–155 | Opcional | Abrir apenas se precisar comparar modelos lado a lado (`grimnir` vs. API externa) além do fluxo dos Caps. 2 e 5. |

## Leitura Opcional (Seletiva)

| Lido | Capítulo / Seção | Páginas | Fase | Prioridade | Aplicação prática no `llmops` |
| :---: | :--- | :---: | :---: | :---: | :--- |
| [ ] | **Cap. 1** — *AI Engineering Stack* | 35–47 | 1 | Seletiva | Panorama rápido das camadas da stack de AI Engineering. |
| [ ] | **Cap. 2** — *Sampling, Test Time Compute e natureza probabilística* | 88–98; 105–110 | 1 e 4 | Seletiva | Controle de temperatura/sampling e comportamento estocástico de LLMs. |
| [ ] | **Cap. 3** — *Embedding* | 134–135 | 3 | Seletiva | Revisão curta antes da ingestão vetorial no Qdrant. |
| [ ] | **Cap. 4** — *Public Benchmarks* | 191–199 | 1 | Seletiva | Interpretar benchmarks públicos na escolha de modelos locais/externos. |
| [x] | **Cap. 5** — *Zero/Few-Shot* ([notas](notas-ai-engineering-caps-5-10.md)) | 213–214 | 2 | Seletiva | Referência rápida ao estruturar templates no Langfuse. |
| [ ] | **Cap. 7** — *Finetuning and RAG* e *Memory Math / Quantization* | 316–318; 322–331 | 1 e 3 | Seletiva | Decidir RAG vs. finetuning e dimensionar modelos quantizados nos 16 GB de VRAM do `grimnir`. |
| [ ] | **Cap. 8** — *Quality/Coverage/Quantity* e *Data Processing* | 368–376; 396–401 | 3 e 5 | Seletiva | Montagem de `evals/datasets/` e pré-processamento em `src/ingestion/index_docs.py`. |
| [x] | **Cap. 9** — *AI Accelerators* (em *Inference Overview*) | 406–411 (trecho) | 1 | Seletiva | Hardware de inferência (GPU, VRAM e largura de banda) para dimensionamento do `grimnir`. |
| [ ] | **Cap. 9** — *Inference Overview (restante) / Service Optimization* | 406–411; 440–447 | 1 | Seletiva | Contexto operacional sobre servidores de inferência e otimização de serviço. |
| [x] | **Cap. 10** — *User Feedback* ([notas](notas-ai-engineering-caps-5-10.md)) | 474–491 | 2 | Seletiva | Coleta de feedback explícito/implícito e mitigação de vieses. |
| [ ] | **Cap. 10** — *Orchestration* | 472–473 | 4 | Seletiva | Coordenação de componentes no agente. |

## Fora do Escopo (Pular Neste Laboratório)

- **Cap. 1** (pp. 2–34), **Cap. 2** (pp. 50–87), **Cap. 3** (pp. 118–124).
- **Cap. 7** (pp. 308–315, 319–321 e 332–361 — finetuning fora do orçamento de hardware inicial).
- **Cap. 8** (pp. 365–367, 377–395 e 401–403) e **Cap. 9** (pp. 419–439).
