#!/usr/bin/env bash
set -euo pipefail

set -a
. ./.env
set +a

docker exec -i lakehouse-postgres sh -c '
  psql -v ON_ERROR_STOP=1 \
    -U "$POSTGRES_USER" \
    -d postgres \
    -v litellm_user="$1" \
    -v litellm_pass="$2" \
    -v litellm_db="$3" \
    -v langfuse_user="$4" \
    -v langfuse_pass="$5" \
    -v langfuse_db="$6"
' _ \
  "$LITELLM_DB_USER" "$LITELLM_DB_PASSWORD" "$LITELLM_DB_NAME" \
  "$LANGFUSE_DB_USER" "$LANGFUSE_DB_PASSWORD" "$LANGFUSE_DB_NAME" <<'SQL'
SELECT format('CREATE ROLE %I LOGIN PASSWORD %L', :'litellm_user', :'litellm_pass')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'litellm_user')\gexec
SELECT format('ALTER ROLE %I WITH LOGIN PASSWORD %L', :'litellm_user', :'litellm_pass')\gexec
SELECT format('CREATE DATABASE %I OWNER %I', :'litellm_db', :'litellm_user')
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = :'litellm_db')\gexec

SELECT format('CREATE ROLE %I LOGIN PASSWORD %L', :'langfuse_user', :'langfuse_pass')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'langfuse_user')\gexec
SELECT format('ALTER ROLE %I WITH LOGIN PASSWORD %L', :'langfuse_user', :'langfuse_pass')\gexec
SELECT format('CREATE DATABASE %I OWNER %I', :'langfuse_db', :'langfuse_user')
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = :'langfuse_db')\gexec
SQL
