#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
d=.private/embedded-interrupt
src=experiments/render-recovery
.private/lean-4.36.0-darwin_aarch64/bin/lean -DwarningAsError=true contracts/RenderRecovery.lean
for name in test schedule; do
  clang++ -O1 -Wall -Wextra -Werror -std=c++17 -fsanitize=address,undefined -fno-sanitize-recover=all "$src/$name.cpp" -o "$d/$name"
done
"$d/test"
"$d/schedule" | node "$src/count.mjs"
docker run --rm --pull=never --network none -v "$PWD/$src:/src:ro" -v "$PWD/$d:/out" -w /out espressif/idf:v5.5.4 sh -ec '
xtensa-esp32s3-elf-g++ -std=gnu++17 -O2 -Wall -Wextra -Werror -fstack-usage -fno-exceptions -fno-rtti -c /src/target.cpp -o recovery.o
xtensa-esp32s3-elf-size recovery.o
cat recovery.su'
