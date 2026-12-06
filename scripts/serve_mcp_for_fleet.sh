#!/usr/bin/env bash
# Run the ClaimShift MCP server (claim record, HHC-01 rules, Liquid d1) behind a Cloudflare quick
# tunnel so LangSmith Fleet can reach it, and print what to paste into Fleet
# (Connections drawer -> + Add custom MCP). Ctrl-C stops the server and the tunnel.
#
#   LIQUID_API_KEY=liquid_... scripts/serve_mcp_for_fleet.sh
#
# Needs cloudflared (brew install cloudflared; no Cloudflare account) and the server's packages
# (pip install -r mcp_server/requirements.txt; a .venv in the repo root is used when present).
# Optional: CLAIMSHIFT_MCP_TOKEN (default: a new random token per run), PORT (default 8765).
# The tunnel URL changes on every run, so Fleet's connection must be re-added after a restart.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ -z "${PYTHON:-}" ]; then
  if [ -x .venv/bin/python ]; then PYTHON=.venv/bin/python; else PYTHON=python3; fi
fi
PORT="${PORT:-8765}"
command -v cloudflared >/dev/null || { echo "cloudflared not found: brew install cloudflared" >&2; exit 1; }
"$PYTHON" -c 'import mcp, uvicorn' 2>/dev/null \
  || { echo "missing packages: $PYTHON -m pip install -r mcp_server/requirements.txt" >&2; exit 1; }
if [ -z "${LIQUID_API_KEY:-}" ] && ! grep -qs '^LIQUID_API_KEY=' .env; then
  echo "note: LIQUID_API_KEY is not set; liquid_d1_system_one will report an error and the agent will fall back" >&2
fi
TOKEN="${CLAIMSHIFT_MCP_TOKEN:-$("$PYTHON" -c 'import secrets; print(secrets.token_urlsafe(24))')}"

LOG="$(mktemp "${TMPDIR:-/tmp}/claimshift-tunnel.XXXXXX")"
cloudflared tunnel --no-autoupdate --url "http://127.0.0.1:$PORT" >"$LOG" 2>&1 &
TUNNEL=$!
trap 'kill "$TUNNEL" 2>/dev/null || true; rm -f "$LOG"' EXIT

HOST=""
for _ in $(seq 1 60); do
  HOST="$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$LOG" | head -1 | sed 's#https://##' || true)"
  [ -n "$HOST" ] && break
  sleep 1
done
if [ -z "$HOST" ]; then
  echo "the tunnel did not start:" >&2
  cat "$LOG" >&2
  exit 1
fi

cat <<EOF

ClaimShift MCP server. In Fleet: Connections drawer -> Add connection -> + Add custom MCP
  URL:            https://$HOST/mcp
  Authentication: Static Headers
  Header:         Authorization
  Value:          Bearer $TOKEN
Add the seven ClaimShift tools and set claim_record_finalize to Ask.
Keep this window open while you test.

EOF

CLAIMSHIFT_MCP_TOKEN="$TOKEN" PORT="$PORT" "$PYTHON" mcp_server/server.py
