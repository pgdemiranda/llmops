#!/usr/bin/env bash
set -euo pipefail

if [ -f ./.env ]; then
  set -a
  . ./.env
  set +a
fi

RETENTION_DAYS="${1:-${CLICKHOUSE_RETENTION_DAYS:-14}}"
if ! [[ "$RETENTION_DAYS" =~ ^[1-9][0-9]*$ ]]; then
  echo "CLICKHOUSE_RETENTION_DAYS invalido: ${RETENTION_DAYS}" >&2
  exit 1
fi

docker exec -i llmops-clickhouse sh -c '
  clickhouse-client \
    --user="$CLICKHOUSE_USER" \
    --password="$CLICKHOUSE_PASSWORD" \
    --multiquery
' <<SQL
-- Necessario no ClickHouse 25.12 ao alterar DDL de events_full (possui indices full-text TYPE text)
SET enable_full_text_index = 1;
ALTER TABLE events_full MODIFY TTL toDate(start_time) + INTERVAL ${RETENTION_DAYS} DAY DELETE;
ALTER TABLE events_core MODIFY TTL toDate(start_time) + INTERVAL ${RETENTION_DAYS} DAY DELETE;
ALTER TABLE scores MODIFY TTL toDate(timestamp) + INTERVAL ${RETENTION_DAYS} DAY DELETE;
SELECT
  name,
  extract(create_table_query, 'TTL [^\\n]+') AS ttl_rule
FROM system.tables
WHERE database = 'default'
  AND name IN ('events_full', 'events_core', 'scores')
ORDER BY name
FORMAT PrettyCompact;
SQL
