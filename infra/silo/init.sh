#!/bin/sh
set -eu

RETENTION_DAYS="${S3_EVENTS_RETENTION_DAYS:-14}"

mc alias set local "${S3_ENDPOINT}" "${SILO_ROOT_USER}" "${SILO_ROOT_PASSWORD}" >/dev/null
mc mb --ignore-existing "local/${S3_BUCKET}" >/dev/null

# Imagem minima pgsty/mc nao inclui grep; usar case nativo do /bin/sh para idempotencia
RULES="$(mc ilm rule ls "local/${S3_BUCKET}" 2>/dev/null || true)"
case "${RULES}" in
  *"events/"*) ;;
  *)
    mc ilm rule add --prefix "events/" --expire-days "${RETENTION_DAYS}" "local/${S3_BUCKET}" >/dev/null
    ;;
esac
