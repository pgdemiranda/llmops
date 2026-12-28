# Notas de Leitura — *AI Engineering* (Caps. 5 e 10 — Fase 2)

[Voltar ao guia do livro](ai-engineering.md) | [Guia consolidado de leituras](README.md)

Notas de fixação das seções selecionadas dos capítulos **5 (pp. 213–234)** e **10 (pp. 465–471 e 474–491)** de *AI Engineering: Building Applications with Foundation Models* (O'Reilly, 2025), referentes à **Fase 2** do laboratório `llmops`.

---

## 1. Capítulo 5 — Prompt Engineering (pp. 213–234)

### In-Context Learning: Zero-Shot e Few-Shot (pp. 213–214)

- **Aprendizado em contexto:** ensinar o modelo pelo prompt sem atualizar seus pesos, funcionando como uma forma de aprendizado contínuo (ex.: incluir documentação nova pós-corte de treinamento).
- **Zero-shot vs. Few-shot:** zero-shot não traz exemplos; few-shot inclui exemplos (*shots*). Modelos mais fortes precisam de menos exemplos para tarefas gerais, mas exemplos específicos de domínio (como uma API pouco vista no treino) ainda fazem grande diferença.
- **Trade-off:** mais exemplos melhoram o aprendizado, mas aumentam o tamanho do prompt, o custo de inferência e consomem a janela de contexto.

### System Prompt e User Prompt (pp. 215–218)

- **Separação de papéis:** o *system prompt* define a descrição da tarefa, persona e regras do desenvolvedor; o *user prompt* traz a solicitação e os dados específicos do usuário.
- **Por baixo dos panos:** ambos são concatenados em um único prompt final antes de entrar no modelo — o ganho de usar *system prompt* bem estruturado está em manter o papel/personalidade de forma mais consistente ao longo da conversa.

### Context Length e Context Efficiency (pp. 218–220)

- **Expansão acelerada:** a janela de contexto cresceu rapidamente (de 1K no GPT-2 para 2M no Gemini 1.5 Pro), mas nem todas as posições do prompt têm o mesmo peso.
- **Perda no meio:** modelos compreendem melhor instruções no início e no fim do prompt do que no meio.
- **Avaliação de contexto longo:** testes como NIAH (*Needle in a Haystack*) e RULER medem se o modelo realmente aproveita prompts longos; se a qualidade cair com o tamanho, encurtar o prompt.

### Prompt Engineering Best Practices (pp. 220–233)

- **Escreva instruções claras e explícitas:** eliminar ambiguidades (ex.: escala exata de notas, o que responder em caso de incerteza), usar personas para definir perspectiva e adotar marcadores explícitos de fim de entrada para saídas estruturadas (como JSON ou classificação), evitando que o modelo apenas continue o texto de entrada.
- **Forneça contexto suficiente:** reduz alucinações ao evitar que o modelo dependa apenas de conhecimento interno potencialmente impreciso (via texto no prompt ou ferramentas de construção de contexto/RAG).
- **Quebre tarefas complexas em subtarefas:** encadear prompts menores (ex.: classificar intenção primeiro e depois gerar a resposta com um prompt específico) melhora confiabilidade frente a um único prompt gigante.
- **Dê tempo para o modelo pensar:** técnicas como *Chain-of-Thought* (CoT) (*"think step by step"*) e *self-critique* melhoram o raciocínio, mas aumentam a latência percebida e o custo por gerarem passos intermediários antes da resposta final.
- **Itere sistematicamente:** conhecer as peculiaridades de cada modelo (alguns preferem instruções no início; outros, no fim), usar playgrounds, versionar mudanças e avaliar cada alteração no contexto do sistema inteiro, não apenas em uma subtarefa isolada.
- **Avalie ferramentas de prompt com cautela:** ferramentas automáticas como DSPy, Promptbreeder e TextGrad otimizam prompts como um "AutoML", mas podem introduzir complexidade, chamadas extras de API e até erros em templates padrão. Começar escrevendo prompts manualmente e inspecionar tudo o que a ferramenta gerar.

### Organize and Version Prompts (pp. 233–234)

- **Separe prompts do código:** armazenar prompts em arquivos dedicados (ex.: `prompts.py`) ou registries desacoplados da lógica da aplicação garante:
  - **Reusabilidade:** várias partes da aplicação usam o mesmo prompt.
  - **Testabilidade:** código e prompts podem ser testados e versionados de forma independente.

---

## 2. Capítulo 10 — Monitoring, Observability e User Feedback (pp. 465–471 e 474–491)

### Monitoring and Observability (pp. 465–471)

- **Monitoramento vs. Observabilidade:**
  - **Monitoramento** acompanha saídas externas para saber *quando* algo quebrou.
  - **Observabilidade** pressupõe que o estado interno pode ser inferido pelas saídas — exige instrumentação suficiente para descobrir *por que* quebrou apenas olhando logs e métricas, sem subir código novo.
- **Métricas orientadas a falhas:** não medir por medir; definir métricas ligadas aos modos de falha (ex.: consistência com o contexto contra alucinações, tokens de entrada/saída e *cache hit rate* contra estouro de custo). Combinar *spot checks* (amostragem rápida) e *exhaustive checks* (todas as requisições), quebrando os dados por usuário, versão de release e versão de prompt/chain.
- **Logs e Traces:**
  - **Logs** são registros imutáveis de eventos; a regra prática é registrar tudo (endpoint, modelo, temperatura/top-p, template de prompt, entrada, prompt final, saídas intermediárias, chamadas de ferramentas e IDs de correlação), pois não se sabe de antemão o que precisará ser depurado. Além de análise automática, inspecionar dados de produção manualmente todos os dias ajuda a recalibrar o que é uma resposta boa ou ruim.
  - **Traces** conectam logs relacionados em uma linha do tempo completa da requisição (ex.: LangSmith/Langfuse), mostrando exatamente em qual etapa ocorreu a falha (processamento, recuperação de contexto ou geração) e o tempo/custo de cada passo.
- **Detecção de Drift:** vigiar duas fontes comuns de mudança silenciosa:
  - **Mudanças no *system prompt*:** edições acidentais em templates compartilhados.
  - **Mudanças no comportamento do usuário:** usuários aprendem a moldar suas perguntas ao longo do tempo (ex.: pedindo respostas mais curtas), alterando métricas sem que o código tenha mudado.

### User Feedback (pp. 474–491)

- **Data Flywheel:** em aplicações conversacionais, o feedback é dado proprietário valioso para avaliação, personalização e melhoria contínua dos modelos.
- **Explícito vs. Implícito:**
  - **Explícito (thumbs up/down, estrelas):** fácil de interpretar, mas esparso e enviesado (usuários insatisfeitos reclamam mais; usuários com pressa evitam dar detalhes).
  - **Implícito (ações e linguagem natural):** muito mais abundante, porém mais ruidoso — exige estudo para interpretar (compartilhar um chat pode indicar tanto elogio quanto erro absurdo).
- **Sinais de feedback conversacional:**
  - **Encerramento precoce (*early termination*):** parar a geração no meio, fechar o app ou deixar o agente sem resposta indica falha na conversa.
  - **Taxa de recusa (*refusal rate*):** respostas frequentes como *"Não posso fazer isso"* sinalizam frustração provável.
  - **Sentimento e reformulações:** correções explícitas ou reescritas imediatas da pergunta revelam lacunas de desempenho ou preferências do usuário.
- **Design de coleta:** coletar ao longo da jornada sem interromper o fluxo (calibração inicial opcional para reduzir atrito) e lembrar que analisar o contexto (ex.: 5 a 10 turnos anteriores) exige cuidado com privacidade e consentimento explícito para dados pessoais (PII).
- **Limitações e vieses:**
  - ***Leniency bias*:** usuários dão notas mais altas do que o merecido para evitar conflito ou trabalho extra (como justificar uma nota baixa).
  - ***Sycophancy* (bajulação):** treinar modelos diretamente sobre feedback humano sem critério pode ensiná-los a concordar com o usuário e dizer o que ele quer ouvir, em vez do que é factualmente correto.

---

## Resumo Rápido para Fixação

- **Cap. 5:** clareza, contexto e exemplos controlam a qualidade; CoT melhora raciocínio ao custo de latência; separar e versionar prompts fora do código.
- **Cap. 10 (Observabilidade):** métricas alertam *quando* falhou; logs e traces mostram *onde* e *por quê*; vigiar drift de prompt e de usuários.
- **Cap. 10 (Feedback):** combinar sinais implícitos e explícitos sem atrapalhar o usuário, protegendo a privacidade e filtrando vieses como *leniency* e *sycophancy*.
