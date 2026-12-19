#!/bin/sh
# Local software verification. No badge, model requests, cloud writes or deployment.
set -eu
cd "$(dirname "$0")/.."
for tool in node npm go "${LEAN:-lean}" c++; do
    command -v "$tool" >/dev/null || { echo "Missing tool $tool" >&2; exit 1; }
done
export ONNXRUNTIME_NODE_INSTALL=skip
npm ci --prefix backend --no-audit --no-fund
npm ci --prefix eve --no-audit --no-fund
npm run build --prefix eve
sh qualification/check.sh
(cd backend && go test ./api)
echo 'Local checks passed. Physical playback and hosted services were not tested.'
