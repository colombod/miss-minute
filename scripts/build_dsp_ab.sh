#!/bin/sh
set -eu
cd "$(dirname "$0")/../firmware"
docker run --rm --pull=never --network none -e MINUTE_DSP_AB=1 -v "$PWD:$PWD" -w "$PWD" "${MINUTE_IDF_IMAGE:-espressif/idf:v5.5.4}" idf.py -B build-dsp-ab reconfigure build
