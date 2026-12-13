#!/bin/sh
# Start the private loopback backend and USB relay, or just relay to Vercel.
set -eu
cd "$(dirname "$0")/.."
py=.private/tools/bin/python
if [ "${1:-}" != "--local" ]; then
  exec "$py" scripts/relay.py --origin https://miss-minute-agent.vercel.app
fi
: "${OPENAI_API_KEY:?Set OPENAI_API_KEY in this shell for local mode}"
node backend/local.mjs &
server=$!
trap 'kill "$server" 2>/dev/null || true' EXIT
trap 'exit 130' INT TERM
sleep 1
kill -0 "$server"
"$py" scripts/relay.py --origin http://127.0.0.1:8787
