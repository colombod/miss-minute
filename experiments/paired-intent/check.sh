#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
d=.private/paired-intent
s=experiments/paired-intent
py=${FIT_PYTHON:-$d/run}
mkdir -p "$d"
"$py" "$s/export.py"
if [ ! -f "$d/once.jsonl" ]; then
    clang++ -I firmware/main -I "$d" -std=c++17 -Wall -Wextra -Werror -O3 -dynamiclib "$s/portable.cpp" -o "$d/portable.dylib"
fi
"$py" "$s/parity.py"
clang++ -I firmware/main -I "$d" -std=c++17 -Wall -Wextra -Werror -O1 -fsanitize=address,undefined -fno-sanitize-recover=all "$s/verify.cpp" -o "$d/sanitized"
"$d/sanitized"
mkdir -p "$d/verify-target"
cp "$d/weights.hpp" "$d/verify-target/"
docker run --rm --pull=never --network none -v "$PWD/$s:/src:ro" -v "$PWD/firmware/main:/fw:ro" -v "$PWD/$d/verify-target:/out" -w /out espressif/idf:v5.5.4 sh -ec '
xtensa-esp32s3-elf-g++ -I/fw -I/out -DESP_TARGET -std=gnu++17 -O2 -Wall -Wextra -Werror -fstack-usage -fno-exceptions -fno-rtti -c /src/portable.cpp -o detector.o
xtensa-esp32s3-elf-size detector.o
xtensa-esp32s3-elf-nm -u detector.o
cat detector.su'
