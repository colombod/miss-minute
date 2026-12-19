#!/bin/sh
set -eu
exec .private/neural-overlap/run experiments/paired-intent/bridge.py worker
