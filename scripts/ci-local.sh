#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

compose=(docker compose)

tool() {
    local group=$1
    shift
    if [[ ${CI_TOOLS_INSTALLED:-0} == 1 ]]; then
        "$@"
    else
        uv run --no-project --python 3.13 --with-requirements "scripts/requirements-$group.txt" "$@"
    fi
}

lint() {
    tool lint ruff check backend
    tool lint ruff format --check backend
    tool lint python - <<'PY'
from pathlib import Path
import yaml

paths = sorted(Path(".github").rglob("*.yml"))
for path in [*paths, Path(".pre-commit-config.yaml"), Path("docker-compose.yml")]:
    yaml.safe_load(path.read_text(encoding="utf-8"))
    print(f"YAML OK: {path}")
PY
    local root=$PWD
    if [[ -n ${MSYSTEM:-} ]]; then root=$(pwd -W); fi
    MSYS_NO_PATHCONV=1 docker run --rm -v "$root:/repo:ro" -w /repo \
        rhysd/actionlint:1.7.12@sha256:b1934ee5f1c509618f2508e6eb47ee0d3520686341fec936f3b79331f9315667 \
        .github/workflows/ci.yml .github/workflows/cd.yml
}

smoke() {
    local addr status
    addr=$("${compose[@]}" port api 8000)
    status=$(curl --silent --show-error --max-time 10 --output /dev/null \
        --write-out '%{http_code}' "http://$addr/health")
    [[ $status == 200 ]] || { echo "/health: HTTP $status" >&2; return 1; }
    "${compose[@]}" exec -T api python - <<'PY'
import json
from urllib.request import urlopen

from websockets.sync.client import connect

with urlopen("http://127.0.0.1:8000/openapi.json", timeout=10) as response:
    paths = json.load(response)["paths"]
methods = {"get", "post", "put", "patch", "delete", "head", "options", "trace"}
count = sum(len(methods.intersection(operations)) for operations in paths.values())
assert count == 15, f"Expected 15 REST operations, got {count}"
with connect("ws://127.0.0.1:8000/ws/events", open_timeout=10, close_timeout=3) as ws:
    event = json.loads(ws.recv(timeout=5))
    assert event["is_simulated"] is True and event["event_id"], event
print(f"HTTP 200, {count} REST operations, WebSocket event {event['event_id']}")
PY
}

audit() {
    tool audit python -m pip_audit -r backend/requirements.txt
}

integration() {
    case "$1" in
        test) "${compose[@]}" exec -T api python -m pytest -q ;;
        migration) "${compose[@]}" exec -T api python -m pytest -q -s tests/test_migrations.py ;;
        smoke) smoke ;;
    esac
}

cleanup() {
    local result=$?
    if (( result )); then "${compose[@]}" logs --no-color >&2 || true; fi
    "${compose[@]}" down -v
}

case "${1:-all}" in
    all)
        lint
        # Give this run its own volume and a host port allocated by Docker.
        export API_PORT=0
        compose+=(--env-file .env.example -f docker-compose.yml -p "rs-ci-$(date +%s)-$$-$RANDOM")
        trap cleanup EXIT
        "${compose[@]}" up -d --build --wait --wait-timeout 120
        integration test
        integration migration
        integration smoke
        audit || echo "Advisory audit returned a finding or an error. See output above." >&2
        ;;
    lint) lint ;;
    audit) audit ;;
    test|migration|smoke) integration "$1" ;;
    *) echo "Usage: bash scripts/ci-local.sh [all|lint|test|migration|smoke|audit]" >&2; exit 2 ;;
esac
