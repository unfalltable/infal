#!/usr/bin/env bash
set -euo pipefail

INFAL_BIN="${INFAL_BIN:-infal}"
BIND_HOST="${BIND_HOST:-0.0.0.0}"
PORT="${PORT:-4320}"
HERE="$(cd "$(dirname "$0")" && pwd)"
VAULT_DIR="$HERE/.infal-vault"
KEY_PREFIX="$HERE/publisher"
DATA_DIR="$HERE/data"
mkdir -p "$DATA_DIR"

echo "[1/4] Checking & running built-in full-sentence specs..."
"$INFAL_BIN" check "$HERE/main.infal" --no-ai --json >/dev/null
"$INFAL_BIN" test "$HERE/main.infal" --no-ai

if [ ! -f "${KEY_PREFIX}.key" ]; then
  echo "[2/4] Generating Ed25519 publisher signing keypair..."
  "$INFAL_BIN" keygen -o "$KEY_PREFIX"
fi

echo "[3/4] Initializing & promoting Ed25519-signed Production Vault..."
"$INFAL_BIN" vault init "$HERE/main.infal" --vault "$VAULT_DIR" --key "${KEY_PREFIX}.key" --force

echo "[4/4] Starting Infal Production Vault Server on http://${BIND_HOST}:${PORT} (SIGTERM/Ctrl+C for graceful drain)..."
exec "$INFAL_BIN" serve --vault "$VAULT_DIR" \
  --pubkey "${KEY_PREFIX}.pub" \
  --host "$BIND_HOST" \
  --port "$PORT" \
  --workers 4 \
  --sandbox "$DATA_DIR" \
  --web "$HERE/web" \
  --drain-timeout 15 \
  --rollback-on-errors 3 \
  --access-log \
  --record-traffic "$DATA_DIR/recorded_traffic.jsonl"
