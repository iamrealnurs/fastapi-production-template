#!/usr/bin/env bash

set -Eeuo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$PROJECT_ROOT"

if [[ -e .env ]]; then
    echo "Environment file already exists: $PROJECT_ROOT/.env"
    echo "Existing configuration will not be overwritten."
    exit 0
fi

if [[ ! -f .env.example ]]; then
    echo "Error: .env.example does not exist." >&2
    exit 1
fi

command -v openssl >/dev/null 2>&1 || {
    echo "Error: openssl is required." >&2
    exit 1
}

umask 077

TEMP_FILE="$(mktemp "$PROJECT_ROOT/.env.tmp.XXXXXX")"

trap 'rm -f "$TEMP_FILE"' EXIT

SECRET_KEY="$(openssl rand -hex 64)"
POSTGRES_PASSWORD="$(openssl rand -hex 32)"
REDIS_PASSWORD="$(openssl rand -hex 32)"

sed \
    -e "s/^SECRET_KEY=CHANGE_ME$/SECRET_KEY=${SECRET_KEY}/" \
    -e "s/^POSTGRES_PASSWORD=CHANGE_ME$/POSTGRES_PASSWORD=${POSTGRES_PASSWORD}/" \
    -e "s/^REDIS_PASSWORD=CHANGE_ME$/REDIS_PASSWORD=${REDIS_PASSWORD}/" \
    .env.example > "$TEMP_FILE"

chmod 600 "$TEMP_FILE"

if ! ln "$TEMP_FILE" .env; then
    echo "Error: unable to create .env without overwriting." >&2
    exit 1
fi

echo "Environment configuration created successfully."
echo "File: $PROJECT_ROOT/.env"
echo "Application and database secrets have been generated."
