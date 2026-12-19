#!/bin/sh
set -eu
umask 077
cd ../../.private/eve-audio
for name in interrupt status steer bridge; do
  if test -s "$name-input.pcm" && test -s "$name-output.pcm"; then
    ffmpeg -loglevel error -y -f s16le -ar 24000 -ac 1 -i "$name-input.pcm" \
      -f s16le -ar 24000 -ac 1 -i "$name-output.pcm" \
      -filter_complex '[0:a]volume=1.6[user];[user][1:a]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.93' \
      -ar 24000 -c:a pcm_s16le "$name.wav"
  fi
done
