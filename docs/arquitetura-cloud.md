# Implementação em Cloud

[Voltar ao índice principal](../README.md)

Como este laboratório foi desenhado sobre padrões abertos (**API compatível com OpenAI**, **OpenTelemetry / OTLP**, **Langfuse v4**, **Qdrant**, **Apache Iceberg**, **FastAPI/Pydantic** e **Promptfoo**), toda a plataforma pode ser portada para nuvem pública preservando o desacoplamento entre gateway, observabilidade, recuperação híbrida, agente com guardrails e gates de avaliação — seja mantendo a mesma stack aberta em containers serverless (mínimo *vendor lock-in*), seja adotando o workflow nativo gerenciado de **AWS**, **GCP** ou **Azure**.

## Sumário

- [Mapa de equivalência por camada](#mapa-de-equivalência-por-camada)
- [Estratégias arquiteturais por plataforma](#estratégias-arquiteturais-por-plataforma)
- [O que muda ao sair do `mimir` + `grimnir` para produção](#o-que-muda-ao-sair-do-mimir--grimnir-para-produção)
- [Como escolher a estratégia](#como-escolher-a-estratégia)

## Mapa de equivalência por camada

| Camada | Local (`mimir` + `grimnir`) | AWS | GCP | Azure |
| :--- | :--- | :--- | :--- | :--- |
| **Gateway LLM, Chaves e Budgets** | LiteLLM Proxy (`:4000`) + Postgres (`litellm`) | LiteLLM em **ECS Fargate / EKS** ou **Amazon Bedrock** (Inference Profiles + API Gateway) | LiteLLM em **Cloud Run** ou **Vertex AI** + **Apigee AI** (quotas, chaves e roteamento) | LiteLLM em **Azure Container Apps** ou **Azure API Management (AI Gateway)** |
| **Inferência (Modelos Abertos e Proprietários)** | Ollama no `grimnir` (RTX 5060 Ti via Tailscale) + OpenRouter fallback | **Amazon Bedrock** (serverless) ou **SageMaker AI Endpoints** (vLLM em GPU `g5`/`g6`) | **Vertex AI Model Garden** (serverless) ou **Cloud Run GPU / GKE** com vLLM | **Azure AI Foundry / Azure OpenAI** (serverless) ou **Azure ML Endpoints** (vLLM em GPU NC/ND) |
| **Observabilidade, Traces e Prompts** | Langfuse v4 (`web` + `worker`) + ClickHouse 25.12 + Postgres + Redis + Silo | Langfuse v4 em **ECS/EKS** (RDS + ElastiCache + S3 + ClickHouse) ou **Bedrock Prompt Management + CloudWatch GenAI Observability (OTLP)** | Langfuse v4 em **Cloud Run/GKE** (Cloud SQL + Memorystore + GCS + ClickHouse) ou **Vertex AI Prompt Management + Cloud Trace (OTLP)** | Langfuse v4 em **Container Apps/AKS** (Azure Postgres + Managed Redis + Blob + ClickHouse) ou **Azure AI Foundry Tracing (OTel -> Application Insights)** |
| **RAG Híbrido (Denso + BM25) e Cache Semântico** | Qdrant `v1.21.0` (`bge-m3` + `Qdrant/bm25` + RRF) + coleção de cache | Qdrant em **ECS/EKS** (ou Qdrant Cloud) ou **Bedrock Knowledge Bases + OpenSearch Serverless** (híbrido) + **ElastiCache (Valkey/Redis)** | Qdrant em **GKE** (ou Qdrant Cloud) ou **Vertex AI RAG Engine + Vector Search** (denso + esparso) / AlloyDB `pgvector` + **Memorystore** | Qdrant em **Container Apps/AKS** (ou Qdrant Cloud) ou **Azure AI Search** (híbrido vetorial + BM25 + RRF nativos) + **Azure Managed Redis** |
| **Dados Estruturados Read-Only (Lakehouse)** | DuckDB `2.0.1` -> Lakekeeper + Silo (Iceberg do `dataops`) | **Amazon S3 Tables / Glue Iceberg REST** via **Athena** ou DuckDB em ECS/Lambda (IAM read-only) | **BigLake Metastore (Iceberg) + BigQuery** (ou DuckDB em Cloud Run) com IAM read-only | **Microsoft Fabric OneLake / ADLS Gen2** (Iceberg/Delta UniForm) via SQL read-only ou DuckDB |
| **Runtime do Agente e Guardrails** | `src/app/agent.py` + FastAPI (`:8088`) + Pydantic v2 + regex/SQL read-only | FastAPI em **ECS Fargate / Lambda** ou **Amazon Bedrock Agents + Bedrock Guardrails** | FastAPI em **Cloud Run** ou **Vertex AI Agent Engine (ADK) + Model Armor** | FastAPI em **Azure Container Apps** ou **Azure AI Foundry Agent Service + Content Safety (Prompt Shields)** |
| **Evals Contínuos e Red-Teaming** | Promptfoo `0.128.0` (CLI / `systemd timer`, 0 MiB em repouso) | Promptfoo em **GitHub Actions / CodeBuild / ECS Scheduled Task** ou **Bedrock Model Evaluations** | Promptfoo em **Cloud Build / Cloud Run Jobs + Cloud Scheduler** ou **Vertex AI Gen AI Evaluation Service** | Promptfoo em **Azure Pipelines / Container Apps Jobs** ou **Azure AI Foundry Evaluations + AI Red Teaming Agent (PyRIT)** |
| **Segurança, Rede e Segredos** | `BIND_ADDR=127.0.0.1`, Tailscale, `.env` | **VPC PrivateLink + IAM Roles + Secrets Manager + KMS** | **VPC Service Controls + Workload Identity + Secret Manager** | **Private Endpoints (VNet) + Managed Identity (Entra ID) + Key Vault** |

## Estratégias arquiteturais por plataforma

### 1. AWS (Amazon Web Services)
- **Rota nativa gerenciada (Amazon Bedrock ponta a ponta):**
  **API Gateway** -> **Amazon Bedrock** (roteamento multi-modelo sem gerenciar GPU + *Application Inference Profiles* para controle de custo) -> **Bedrock Knowledge Bases** sobre **OpenSearch Serverless** (busca híbrida vetorial + BM25 sobre documentos no S3) -> **Bedrock Agents** com *Action Groups* (Lambda consultando **S3 Tables / Athena** em modo read-only) protegidos por **Bedrock Guardrails** (detecção de *prompt injection*, PII, tópicos proibidos e checagem de *grounding*) -> **Bedrock Prompt Management** + **CloudWatch GenAI Observability (OTLP)** -> **Bedrock Model Evaluations** (ou Promptfoo no CodeBuild/GitHub Actions para red-teaming no CI).
- **Rota portátil ("lift-and-shift" da stack aberta deste repo):**
  Manter intactos **LiteLLM Proxy**, **Langfuse v4**, **Qdrant**, **FastAPI (`agent.py`)** e **Promptfoo**: rodar LiteLLM, Langfuse (`web`/`worker`) e a API FastAPI em **ECS Fargate** apoiados por **RDS PostgreSQL**, **ElastiCache (Valkey/Redis)** e **Amazon S3** (bucket `llmops` com Lifecycle Policy de 14 dias substituindo o ILM do Silo); hospedar **ClickHouse** e **Qdrant** em instâncias dedicadas (ou versões Cloud gerenciadas); trocar o Ollama do `grimnir` por **Bedrock** (serverless) ou **SageMaker AI com vLLM**; e rodar `make eval` + `make redteam` (Promptfoo) em **ECS Scheduled Tasks** via EventBridge Scheduler ou direto no CI/CD.

### 2. GCP (Google Cloud Platform)
- **Rota nativa gerenciada (Vertex AI + BigLake + Model Armor):**
  **Apigee AI** (chaves virtuais, rate limit e cotas por consumidor) -> **Vertex AI Model Garden** (Gemini + modelos abertos como Llama/Qwen e embeddings sem servidor) -> **Vertex AI RAG Engine** + **Vertex AI Vector Search** (suporte nativo a vetores densos e esparsos) -> **Vertex AI Agent Engine** com ferramentas lendo o lakehouse Iceberg via **BigLake Metastore + BigQuery** -> **Model Armor** atuando como guardrail gerenciado de entrada/saída contra *prompt injection*, *jailbreak* e vazamento de dados sensíveis -> **Vertex AI Prompt Management + Cloud Trace (OTLP)** -> **Vertex AI Gen AI Evaluation Service** para regressão contínua.
- **Rota portátil (ultraleve com `Cloud Run` — menor custo e máximo reuso deste repo):**
  Empacotar exatamente os serviços e o código Python deste repositório: **LiteLLM Proxy** e **FastAPI (`src/server/api.py`)** em **Cloud Run** (com *scale-to-zero* ou 1 instância mínima), **Langfuse v4** com **Cloud SQL (Postgres)** + **Memorystore (Redis)** + **GCS** (Lifecycle de 14 dias) + ClickHouse dedicado/Cloud, **Qdrant** em GKE/Compute Engine (ou Qdrant Cloud), inferência via **Vertex AI** ou **Cloud Run com GPU** (substituindo o `grimnir` sob demanda) e **Promptfoo** (`make eval` / `make redteam`) rodando em **Cloud Run Jobs** disparados por **Cloud Scheduler** ou no **Cloud Build**.

### 3. Azure (Microsoft Azure)
- **Rota nativa gerenciada (Azure AI Foundry + AI Search + APIM):**
  **Azure API Management (AI Gateway)** (governança de tokens, rate limit por assinatura, fallback multi-região/multi-modelo e **cache semântico nativo** com Azure Managed Redis) -> **Azure AI Foundry / Azure OpenAI** -> **Azure AI Search** (destaque nativo para a Fase 3: combina índice vetorial denso + BM25 + **RRF** + *semantic reranker* gerenciados sem manter cluster próprio) -> **Azure AI Foundry Agent Service** integrado a consultas read-only no **Microsoft Fabric OneLake** e protegido por **Azure AI Content Safety (Prompt Shields)** -> **Foundry Tracing (OpenTelemetry -> Application Insights)** -> **Foundry Evaluations** + **AI Red Teaming Agent** (baseado em PyRIT) para testes automatizados de regressão e ataques adversariais.
- **Rota portátil (`Azure Container Apps` + serviços gerenciados):**
  Executar **LiteLLM Proxy**, **Langfuse v4** e **FastAPI (`agent.py`)** em **Azure Container Apps** (escala por HTTP/fila sem operar Kubernetes), usando **Azure Database for PostgreSQL**, **Azure Managed Redis**, **Azure Blob Storage** (Lifecycle 14 dias) e ClickHouse/Qdrant gerenciados ou em AKS; manter os mesmos YAMLs do **Promptfoo** (`evals/promptfooconfig.yaml` e `evals/redteam.yaml`) em **Azure Container Apps Jobs** ou **Azure Pipelines / GitHub Actions**.

## O que muda ao sair do `mimir` + `grimnir` para produção

Ao migrar qualquer uma das rotas acima para ambiente corporativo, cinco ajustes operacionais passam a ser obrigatórios além do que validamos localmente:

1. **Inferência elástica sem GPU doméstica:** substituir o `Ollama` single-node do `grimnir` por endpoints serverless gerenciados (Bedrock / Vertex / Foundry) ou por **vLLM** com *continuous batching*, *autoscaling* por fila/latência (TTFT/TPOT) e failover multi-região.
2. **Privacidade, PII e governança nos traces:** ativar mascaramento/redação de PII antes de gravar `Input`/`Output` via OTLP no Langfuse/ClickHouse ou CloudWatch/App Insights, com criptografia via KMS/Key Vault e retenção formal por política de compliance.
3. **CI/CD com evals e red-team como gate obrigatório:** executar `evals/promptfooconfig.yaml` e `evals/redteam.yaml` automaticamente em todo Pull Request que altere `src/app/agent.py`, chunking em `src/ingestion/index_docs.py` ou versão de prompt (`staging -> production`), bloqueando deploy quando o Promptfoo retornar exit code `100`.
4. **Multi-tenancy e FinOps no gateway:** emitir chaves virtuais por aplicação/equipe com teto de orçamento mensal, rate limit por RPM/TPM, fallback por custo/latência e alertas de anomalia de gasto de tokens (incluindo `reasoning_tokens`).
5. **Alta disponibilidade e backup de estado:** migrar ClickHouse e Qdrant de volumes locais únicos para instâncias com snapshot automático, réplicas e *zero-downtime reindexing* ao trocar modelo de embedding (`bge-m3` -> outro modelo exige reindexação completa e invalidação do cache semântico).

## Como escolher a estratégia

- **Máximo reuso 1:1 deste repositório e menor *vendor lock-in*:** manter **LiteLLM + Langfuse v4 + Qdrant + FastAPI + Promptfoo** sobre **GCP Cloud Run**, **AWS ECS Fargate** ou **Azure Container Apps**, trocando apenas Postgres, Redis, Object Storage e inferência pelos serviços gerenciados da nuvem escolhida.
- **Time padronizado em AWS com foco em governança rápida:** **Amazon Bedrock** + **Bedrock Guardrails** + **Knowledge Bases (OpenSearch)** + **S3 Tables/Athena** + Promptfoo no CI/CD.
- **Time padronizado em GCP com dados já em BigQuery/BigLake:** **Vertex AI Model Garden + RAG Engine + Agent Engine + Model Armor + BigLake Iceberg** (ou rota híbrida mantendo Langfuse v4 e Promptfoo em Cloud Run).
- **Time padronizado em Azure / ecossistema Microsoft:** **Azure API Management (AI Gateway)** + **Azure AI Search** (híbrido + RRF nativo) + **Azure AI Foundry** (Prompt Shields + Evaluations + AI Red Teaming Agent).
- **Por que começar aberto compensa:** como o código do agente fala apenas com a interface padrão **OpenAI (`/v1`)**, exporta telemetria em **OpenTelemetry (OTLP)** e separa recuperação, cache e evals em fronteiras limpas, é possível migrar uma camada de cada vez (por exemplo, trocar só o Ollama pelo Bedrock/Vertex/Foundry ou só o Qdrant pelo Azure AI Search) sem reescrever a aplicação nem descartar o *golden dataset* e a suíte de red-teaming.
