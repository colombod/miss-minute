#!/bin/sh
set -eu
umask 077
mkdir -p ../../.private/eve-audio
cd ../../.private/eve-audio
say -v Samantha -r 165 -o status.aiff 'Check the task register. What are we waiting for from Wrath?'
say -v Samantha -r 170 -o count.aiff 'Count slowly from one to twenty.'
say -v Samantha -r 175 -o stop.aiff 'Stop. Just say pineapple.'
for name in status count stop; do
  ffmpeg -loglevel error -y -i "$name.aiff" -ar 24000 -ac 1 -f s16le "$name.pcm"
  test -s "$name.pcm"
done
