# Notas de Leitura — *Machine Learning Platform Engineering* (Seções 12.4 e 13.1)

[Voltar ao guia do livro](machine-learning-platform-engineering.md) | [Guia consolidado de leituras](README.md)

Notas de fixação das seções **12.4 (pp. 399–408)** e **13.1 (pp. 413–420)** de *Machine Learning Platform Engineering* (Manning, 2026), referentes à **Fase 2** do laboratório `llmops`.

---

## 1. Seção 12.4 — Observability for LLM applications

### Por que métricas tradicionais não bastam

- Métricas clássicas (CPU, memória, tempo de resposta) mostram **quando** algo quebrou, mas não explicam **por que** um sistema RAG deu uma resposta irrelevante ou pouco útil.
- Em sistemas RAG, uma mudança no *system prompt* ou na etapa de recuperação impacta o comportamento tanto quanto trocar a versão do modelo.

### Langfuse na prática (Docker e integração)

- **Setup local/controlado:** pode ser subido via Docker (`docker compose up`), oferecendo interface web, banco de dados e workers com controle total dos dados (além de suporte a Kubernetes e nuvem).
- **Integração com baixo atrito:** ao adicionar o `CallbackHandler` do Langfuse ao pipeline (ex.: `DakkaBotCore`), a plataforma passa a registrar automaticamente:
  - **Chamadas ao LLM:** prompts de entrada, respostas, uso de tokens e latência.
  - **Operações de retrieval:** embeddings da consulta e metadados dos documentos recuperados.
  - **Execução da cadeia (spans):** tempo e tokens gastos em cada etapa (*retrieval*, *augmentation*, *generation*).
  - **Erros e custos:** stack traces com contexto e custo estimado por consulta.

### Métricas de consumo de tokens para monitorar em produção

- **Razão de tokens (*input/output ratio*):** indicador de eficiência para otimizar prompts e montagem de contexto.
- **Utilização de contexto:** quanto da janela de contexto enviada realmente agrega valor versus preenchimento desnecessário (*padding*).
- **Custo por tipo de consulta:** consultas de *troubleshooting* podem consumir até 10x mais tokens que perguntas factuais simples.
- **Detecção de desperdício (*token waste*):** identifica gerações repetitivas ou respostas prolixas que aumentam custos sem melhorar a qualidade.

---

## 2. Seção 13.1 — Langfuse Prompt Management (Prompts como Código)

### Prompts como infraestrutura crítica

- Em aplicações com LLMs, parte central da lógica de negócio sai do código (Python/JS) e vai para o prompt em linguagem natural.
- Um *system prompt* robusto em produção deve ser explícito sobre o que fazer e o que nunca fazer, cobrindo:
  - **Persona e papel:** define identidade e nível de especialização.
  - **Restrições e guardrails:** limites de segurança (ex.: nunca revelar credenciais), escopo e proibição de suposições sobre dados ausentes.
  - **Formato e estilo de saída:** estrutura esperada da resposta.
  - **Segurança operacional:** proteção contra exposição de chaves e procedimentos de escalonamento.
  - **Modularidade:** estrutura extensível para evoluir conforme novos casos de borda surgem.

### Gerenciamento centralizado no Langfuse (CMS para prompts)

- **Desacoplamento código x prompt:** em vez de manter strings fixas (*hardcoded*) no repositório, o Langfuse funciona como um CMS de prompts, permitindo atualizar instruções sem precisar de redeploy da aplicação.
- **Configuração acoplada ao prompt:** no Langfuse, o prompt armazena não só o texto, mas também parâmetros de execução (`model`, `temperature`, `max_tokens`) e tags. O código da aplicação fica mínimo (apenas credenciais e inicialização base).
- **Labels de ambiente e promoção segura:** uso de labels como `production`, `staging` e `experimental` para testar novas versões e promovê-las ou fazer rollback apenas trocando a etiqueta, sem reiniciar serviços.
- **Resiliência com fallback:** se o carregamento do prompt principal falhar, a aplicação aciona um prompt de contorno (*boundary prompt*) para responder de forma segura ao usuário.
- **Testes A/B orientados a dados:** permite rotear percentuais de tráfego entre variantes de prompt e cruzar os resultados diretamente com os traces de qualidade, custo e satisfação do usuário no Langfuse.

---

## Resumo Rápido para Fixação

- **12.4 (Observabilidade):** CPU/latência dizem *quando* falhou; tracing de spans + métricas de tokens no Langfuse mostram *por que* falhou e onde o custo está indo.
- **13.1 (Gestão de Prompts):** trate prompts como código versionado, mas mantenha-os fora do código-fonte usando labels, configuração centralizada, fallback e testes A/B.
