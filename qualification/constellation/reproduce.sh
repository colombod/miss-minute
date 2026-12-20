#!/bin/sh
# Reproduce the clean install on an ARM64 Linux Docker daemon.
set -eu
umask 077
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
work=$(cd "$work" && pwd -P)
fetch_release() {
    repo=$1
    tag=$2
    artifact=$3
    expected=$4
    if [ -n "${MINUTE_DIST:-}" ]; then
        cp "$MINUTE_DIST/$artifact" "$work/"
    else
        gh release download "$tag" --repo "microsoft/amplifier-constellation-$repo" \
          --pattern "$artifact" --dir "$work"
    fi
    (
        cd "$work"
        printf '%s  %s\n' "$expected" "$artifact" | shasum -a 256 -c -
        tar -xzf "$artifact" "agent-$repo"
    )
}
fetch_release instance v0.22.23 agent-instance-aarch64-unknown-linux-gnu.tar.gz \
  9168c52cdaf86ccbe63cb30cc2645e19b501e7d096e8f84837f2d065db38f2ea
fetch_release observatory v0.12.6 agent-observatory-0.12.6-aarch64-unknown-linux-gnu.tar.gz \
  03b27cbb87a360f83a9ab8fd248204261c6def3654e2c84e87cb10a4e1062ea3
chmod 755 "$work" "$work/agent-instance" "$work/agent-observatory"
docker run --rm --platform linux/arm64 --network none --cap-drop=ALL --read-only \
  --tmpfs /tmp:exec,mode=1777 -v "$work:/dist:ro" -v "$PWD/constellation:/src:ro" \
  -v "$PWD/qualification/constellation:/checks:ro" --user 65534:65534 \
  python:3.13-slim-trixie sh /checks/clean.sh
