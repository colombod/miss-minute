#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
d=.private/embedded-interrupt
src=experiments/embedded-interrupt
clang++ -std=c++17 -Wall -Wextra -Werror -O1 -fsanitize=address,undefined -fno-sanitize-recover=all "$src/harness.cpp" -o "$d/safety"
"$d/safety" --check
clang++ -std=c++17 -Wall -Wextra -Werror -O2 "$src/harness.cpp" -o "$d/replay"
docker run --rm --pull=never --network none -v "$PWD/$src:/src:ro" -v "$PWD/$d:/out" -w /out espressif/idf:v5.5.4 sh -ec '
xtensa-esp32s3-elf-g++ -std=gnu++17 -O2 -Wall -Wextra -Werror -fstack-usage -fno-exceptions -fno-rtti -c /src/target.cpp -o target.o
xtensa-esp32s3-elf-size target.o
xtensa-esp32s3-elf-nm -u target.o
cat target.su
xtensa-esp32s3-elf-objdump -d target.o > target.asm'
