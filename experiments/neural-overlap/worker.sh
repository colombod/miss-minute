#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
d=.private/neural-overlap
exec "$d/jdk/Contents/Home/bin/java" -Dorg.bytedeco.javacpp.cachedir="$PWD/$d/native" -cp "$d:$d/*" DuplexAec "$d"
