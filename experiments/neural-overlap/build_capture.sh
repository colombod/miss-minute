#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
d=.private/neural-overlap/target
src=experiments/neural-overlap
mkdir -p "$d"
clang++ -I firmware/main -std=c++17 -Wall -Wextra -Werror -O1 -fsanitize=address,undefined -fno-sanitize-recover=all "$src/capture_test.cpp" -o "$d/verify"
"$d/verify"
docker run --rm --pull=never --network none -v "$PWD/$src:/src:ro" -v "$PWD/firmware/main:/fw:ro" -v "$PWD/$d:/out" -w /out espressif/idf:v5.5.4 sh -ec '
xtensa-esp32s3-elf-g++ -I/fw -std=gnu++17 -O2 -Wall -Wextra -Werror -fstack-usage -fno-exceptions -fno-rtti -c /src/capture_target.cpp -o pair.o
xtensa-esp32s3-elf-size pair.o
xtensa-esp32s3-elf-nm -u pair.o
cat pair.su'
