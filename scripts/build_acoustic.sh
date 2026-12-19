#!/bin/sh
set -eu
cd "$(dirname "$0")/../firmware"
# Separate directory prevents a lab-only USB command entering a release.
docker run --rm -e MINUTE_ACOUSTIC_LAB=1 -v "$PWD:$PWD" -w "$PWD" "${MINUTE_IDF_IMAGE:-espressif/idf:v5.5.4}" idf.py -B build-acoustic build
