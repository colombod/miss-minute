#!/bin/sh
set -eu
cd "$(dirname "$0")/../../experiments/voice-agent"
sh fixtures.sh
cd ../../.private/eve-audio
umask 077
clip() {
  say -v Samantha -r "$2" -o "$1.aiff" "$3"
  ffmpeg -y -loglevel error -i "$1.aiff" -ar 24000 -ac 1 -f s16le "$1.pcm"
  test -s "$1.pcm"
}
clip save 160 'Please remember that my favorite flower is a blue orchid.'
clip recall 160 'What is my favorite flower?'
clip draft 160 'Ask Wrath to reply only with clock ready.'
clip confirm 155 'Confirm send.'
clip job 155 'Agent status.'
clip fifty 180 'Count from one through fifty, one number per second, without stopping.'
clip resume 180 'Resume counting where you left off, all the way to fifty.'
clip finish 180 'Resume counting where you left off through fifty, at two numbers per second.'
clip follow 175 'What is two plus two?'
