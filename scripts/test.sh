#!/usr/bin/env sh
set -eu

cd "$(dirname "$0")/.."
docker compose up -d --build
docker compose exec -T api python -m pytest -q "$@"
