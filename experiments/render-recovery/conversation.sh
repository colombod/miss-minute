#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
clang++ -O2 -Wall -Wextra -Werror -std=c++17 -dynamiclib experiments/render-recovery/virtual_badge.cpp -o .private/embedded-interrupt/virtual.dylib
PYTHONPATH=scripts .private/tools/bin/python experiments/render-recovery/conversation.py
