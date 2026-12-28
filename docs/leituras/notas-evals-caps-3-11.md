# Notas de Leitura — *Evals for AI Engineers* (Caps. 3 e 11)

[Voltar ao guia do livro](evals-for-ai-engineers.md) | [Guia consolidado de leituras](README.md)

Notas consolidadas dos capítulos **3 (pp. 52–68)** e **11 (pp. 198–204)** de *Evals for AI Engineers* (Shreya Shankar & Hamel Husain), referentes à **Fase 2** do laboratório `llmops`.

---

## Parte II — Capítulo 3: Error Analysis (pp. 52–68)

O capítulo detalha a etapa **Analyze** do ciclo *Analyze–Measure–Improve*: observar o que o sistema realmente faz em execução e construir uma taxonomia estruturada de onde ele falha, usando como exemplo contínuo um assistente de CRM imobiliário.

### 1. Terminologia Fundamental

- **Query:** a entrada original enviada ao sistema (por um usuário no chat, por pipelines automatizados, jobs agendados ou chamadas de API).
- **Trace:** a sequência completa de ações produzida pelo sistema em resposta à query (passos do LLM, chamadas de ferramentas, entradas/saídas intermediárias e resposta final).
- **Não determinismo:** como executar a mesma query duas vezes pode gerar traces diferentes, um único trace mostra apenas um caminho possível. Falhas intermitentes devem ser testadas várias vezes para medir sua frequência.

### 2. Criando o Dataset Inicial de Traces

- **Tamanho e critério de parada:** um bom ponto de partida é cerca de 100 traces, mas o critério real é a **saturação** — o momento em que novos traces param de revelar novas categorias de erro (ex.: após 60 traces, os últimos 20 caem apenas em modos de falha já mapeados).
- **Via logs de produção (preferencial):** amostrar casos de uso variados. Em bases pequenas, usar amostragem aleatória; em bases grandes, usar clustering (por embeddings ou palavras-chave), além de priorizar sinais de experiência ruim (thumbs-down, reformulações repetidas da mesma pergunta, troca de canal) e consultar especialistas de domínio para identificar casos difíceis.
- **Via queries sintéticas (quando não há logs):** evitar pedir diretamente ao LLM para "gerar 50 queries", pois gera entradas genéricas e repetitivas. O método recomendado tem camada de indireção:
  1. **Definir dimensões:** eixos onde a aplicação tende a falhar (motivados pelo uso real ou testes iniciais).
  2. **Gerar tuplas:** combinações estruturadas com um valor de cada dimensão.
  3. **Gerar queries e exportar traces:** converter cada tupla em linguagem natural, rodar na aplicação ponta a ponta e exportar todos os passos (via plataformas como Braintrust, LangSmith, Weave ou em JSON/planilha com uma linha por trace).

### 3. Open Coding (Leitura e Rotulagem Livre)

- Adaptado da pesquisa qualitativa: ler os traces pela perspectiva do usuário e escrever anotações curtas e livres sobre o que parece errado, sem impor categorias prévias nem pensar em correções ainda.
- **Focar na primeira falha (upstream):** um erro inicial costuma gerar uma cascata de erros posteriores; corrigir a causa raiz frequentemente resolve toda a cadeia.
- **Julgamento binário:** atribuir um veredito holístico (aceitável vs. inaceitável) a cada trace força clareza sobre o que é falha, mesmo em casos limítrofes.
- **Critério:** continuar até anotar pelo menos 20 traces problemáticos e não surgirem novos modos de falha.

### 4. Axial Coding (Estruturação dos Modos de Falha)

- Agrupar as anotações livres do *open coding* em categorias de ordem superior que formam a taxonomia de modos de falha da aplicação.
- **Separar por causa e correção:** falhas aparentemente parecidas podem exigir soluções distintas e devem ser separadas (ex.: alucinação de metadados do imóvel vs. alucinação de ações do usuário).
- **Cuidado com LLMs:** não usar LLMs para o *open coding* nem para criar a taxonomia do zero — eles têm viés para categorias genéricas ("alucinação", "tom") e ignoram falhas específicas da aplicação. Um LLM pode ajudar apenas no *axial coding*, agrupando exclusivamente as anotações já escritas manualmente.

### 5. Rotulagem Estruturada e Iteração

- **Planilha binária:** criar uma coluna para cada modo de falha e marcar `1` (presente) ou `0` (ausente) por trace. Isso permite calcular a taxa de prevalência de cada falha e priorizar o que corrigir primeiro.
- **Iteração e refinamento:** é comum passar por 2 a 3 rodadas de análise, fundindo categorias indistinguíveis, dividindo categorias com causas diferentes ou adicionando novos modos descobertos em rodadas seguintes (ex.: erros de ambiguidade de localização, como assumir uma cidade local sem confirmar).

### 6. Armadilhas Comuns

- Testar com dados sintéticos ou amostras que não representam a diversidade e a dificuldade real dos usuários.
- Pular o *open coding* e adotar taxonomias genéricas de artigos ou métricas prontas de fornecedores.
- Olhar apenas para a saída final em vez de inspecionar o trace completo.

---

## Parte IV — Capítulo 11: Data Analysis for Traces (pp. 198–204)

Enquanto o Capítulo 3 foca na leitura detalhada de traces individuais, o Capítulo 11 amplia a escala usando técnicas de análise de dados para identificar padrões agregados e decidir quais traces ler de perto.

### 1. EDA e Clustering para Gerar Hipóteses

- **EDA (Análise Exploratória de Dados):** conceito de John Tukey como contraponto à análise confirmatória — explorar, plotar, agrupar e filtrar dados para formular hipóteses claras antes de testá-las.
- **Clusters não são modos de falha:** um erro crítico é tratar um cluster ou gráfico diretamente como um modo de falha. Eles são apenas sinais para ler os traces daquela fatia e confirmar ou descartar a hipótese.
- **O que clusterizar:** se clusterizar queries só revela tópicos óbvios (agendamento, busca, e-mail), mudar o alvo para a saída final (ex.: descobrir um grupo de e-mails que começam com longos pedidos de desculpas antes de listar imóveis).
- **Extração de características via LLM:** ao usar um LLM para extrair atributos para clustering, validar a precisão da extração em um pequeno conjunto rotulado manualmente; se a acurácia ficar abaixo de 90%, os clusters não serão confiáveis (voltar a regras determinísticas ou rotulagem manual para os atributos principais).

### 2. Estatísticas Descritivas por Trace (Além do Clustering)

- **Plotar distribuições:** histogramas ou box plots de turnos por sessão, latência ou tokens revelam formatos unimodais, bimodais (dois grupos distintos de usuários ou dois modos de falha misturados — dividir e ler cada modo separadamente) ou de cauda longa (outliers muito maiores que o normal).
- **Tabulação cruzada (*cross-tabulation*):** cruzar sinais como thumbs-down por persona, versão do agente, horário ou duração da sessão para localizar onde as falhas se concentram.
- **Correlações entre métricas:** plotar chamadas de ferramentas contra latência ou contra taxa de thumbs-down para encontrar relações suspeitas e investigar os traces correspondentes.

### 3. Dos Clusters às Hipóteses Confirmadas

Antes de transformar um padrão em modo de falha oficial da taxonomia, aplicar um protocolo leve de validação:

1. Ler 20 traces do cluster candidato com atenção.
2. Definir um critério testável baseado no que foi observado.
3. Verificar se o critério vale para 70% a 80% dos traces do cluster. Se valer, o padrão é real; se não, o cluster é heterogêneo e precisa ser dividido ou reexaminado.

### 4. Busca Semântica para Expandir Falhas Conhecidas

- Após descobrir um modo de falha específico em poucos exemplos, a busca semântica ajuda a encontrar outros traces semelhantes na base para medir a população afetada.
- **Limitação:** similaridade de embeddings tende a agrupar por palavras de tópico (ex.: ambos citam "agendamento de visita") em vez do erro exato (ex.: "agendamento duplicado").
- **Contorno prático:** avaliar precisão e recall contra um pequeno conjunto rotulado e, se necessário, pedir a um agente/LLM para extrair características específicas da aplicação ou um resumo curto de cada trace, gerando embeddings sobre essas características.

### 5. Uso de Assistentes de Código com IA (Claude Code, Codex)

- **Como acelerar:** colocar arquivos de traces (JSON/JSONL), descrição dos campos e código da aplicação no diretório de trabalho para que o assistente gere gráficos de distribuição, rascunhe expressões regulares/rubricas, resuma clusters ou faça buscas diretas por padrões.
- **Regra de ouro:** usar o assistente para encontrar, resumir, buscar e plotar — **não para concluir**.
- **Validação causal:** se o assistente propuser uma explicação para por que os traces falham, tratar como hipótese. Validar alterando uma única variável (prompt, ferramenta ou parâmetro) e comparando contra um conjunto golden antes e depois.

### 6. Armadilhas Comuns

- Tratar rótulos de clusters como verdade absoluta sem ler os traces subjacentes.
- **Ignorar variáveis de confusão (*confounders*):** ex.: traces com mais de 5 chamadas de ferramentas podem falhar mais não pelo número de chamadas em si, mas porque queries complexas exigem mais ferramentas e são naturalmente mais difíceis — sempre estratificar por complexidade da query, segmento de usuário ou horário.
- **Viés de casos extremos:** analisar apenas clusters, outliers e resultados de busca semântica distorce a percepção do sistema. Incluir sempre uma amostra aleatória em cada sessão para calibrar a visão geral da qualidade.
