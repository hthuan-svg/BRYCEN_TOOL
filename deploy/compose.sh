#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="$ROOT/deploy/.env"
COMPOSE_FILE="$ROOT/docker-compose.yml"
PROD_FILE="$ROOT/deploy/docker-compose.prod.yml"

if [[ ! -f "$ENV_FILE" ]]; then
    echo "deploy/.env is missing; run deploy/init-secrets.sh <host> first" >&2
    exit 1
fi

exec docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" -f "$PROD_FILE" "$@"
