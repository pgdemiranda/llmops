.PHONY: init-db apply-ttl up-core up down logs ps stats check-gateway check-grimnir ingest chat api eval redteam

DATAOPS_DIR ?= ../dataops
MLOPS_DIR ?= ../mlops
BIND_ADDR ?= 127.0.0.1
LITELLM_PORT ?= 4000
API_PORT ?= 8088
PROMPTFOO_VERSION ?= 0.128.0

init-db:
	./infra/postgres/init.sh

apply-ttl:
	./infra/clickhouse/apply_ttl.sh

up-core:
	cd $(DATAOPS_DIR) && docker compose up -d postgres silo silo-init lakekeeper
	cd $(MLOPS_DIR) && docker compose up -d redis
	docker exec mlops-redis redis-cli CONFIG SET maxmemory-policy noeviction >/dev/null

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f --tail=100

ps:
	docker compose ps -a

stats:
	docker stats --no-stream --format "table {{.Name}}\t{{.MemUsage}}\t{{.MemPerc}}"

check-gateway:
	curl -sf http://$(BIND_ADDR):$(LITELLM_PORT)/health/readiness && echo ""

check-grimnir:
	@bash -lc 'set -a && . ./.env && set +a && curl -sf --max-time 5 "http://$${GRIMNIR_TAILSCALE_IP}:11434/api/tags" && echo ""'

ingest:
	uv run python -m src.ingestion.index_docs ingest

chat:
	@test -n "$(Q)" || (echo 'Uso: make chat Q="sua pergunta"' >&2 && exit 1)
	uv run python -m src.app.agent "$(Q)"

api:
	uv run uvicorn src.server.api:app --host $(BIND_ADDR) --port $(API_PORT)

eval:
	@bash -lc 'set -a && . ./.env && set +a && export NVM_DIR="$$HOME/.nvm" && [ -s "$$NVM_DIR/nvm.sh" ] && . "$$NVM_DIR/nvm.sh" && export PROMPTFOO_PYTHON="$$(pwd)/.venv/bin/python" PROMPTFOO_DISABLE_TELEMETRY=1 && npx --yes promptfoo@$(PROMPTFOO_VERSION) eval -c evals/promptfooconfig.yaml --no-cache --no-progress-bar -o /tmp/llmops-eval-latest.json; rc=$$?; uv run python scripts/fase5_summary.py /tmp/llmops-eval-latest.json; exit $$rc'

redteam:
	@bash -lc 'set -a && . ./.env && set +a && export NVM_DIR="$$HOME/.nvm" && [ -s "$$NVM_DIR/nvm.sh" ] && . "$$NVM_DIR/nvm.sh" && export PROMPTFOO_PYTHON="$$(pwd)/.venv/bin/python" PROMPTFOO_DISABLE_TELEMETRY=1 && npx --yes promptfoo@$(PROMPTFOO_VERSION) eval -c evals/redteam.yaml --no-cache --no-progress-bar -o /tmp/llmops-redteam-latest.json; rc=$$?; uv run python scripts/fase5_summary.py /tmp/llmops-redteam-latest.json; exit $$rc'
