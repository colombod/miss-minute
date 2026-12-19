# Paced English counting

On December 19 a physical speaker reference contained “thirty-eight, twenty-nine, forty”. Two interruption answers and both resumptions were correct. The first wrong numeral came much later. A playback checkpoint alone cannot guarantee the contents of generated audio. This run establishes a spoken substitution. It does not establish whether the provider's corresponding text said 29 or 39.

The gateway now provides an ordered readout on the scoped duplex path. It recognizes an explicit ascending count beginning at one, ending at an integer from 1 through 99, with one number per second. It recognizes a plain resume request for that count. For example, “Count from one to thirty-two, one number per second” selects the reader. “What is thirty-two plus one?” stays with Live. Other languages, different rates and unrecognized phrasing use normal model speech and do not have the same ordering guarantee.

Live supplies the input transcript. The gateway waits for the turn to seal, requests silence from the model, discards overlapping model audio for that readout, and offers the next word at each 50-frame interval. The fixed voice for numbers differs from Live's conversational voice. The same limiter, reply ownership, cut handling and render receipt checks apply to both. On a confirmed interruption, the gateway drops queued speech and starts a fresh Live conversation for the question. A rejected vote replays the unacknowledged suffix before advancing. An uncertain checkpoint calls for clarification. The gateway never credits a number solely because it generated that number. The spoken answers are generated in response to the question.

A stronger prompt could still yield a substitution. Synthesizing individual numbers during a call would add variable startup latency, request cost and failure points. The shipped vocabulary costs 4,752,000 bytes on the server. It adds no firmware storage or per-word API request. It contains no prompts, questions, answers, microphone recordings or trained classifier data.

## Rebuild or audit

The original 99 one-second mono slots use 24 kHz signed 16-bit little-endian PCM. Slot zero contains one. The loader verifies size and SHA-256. Regeneration is optional. The shipped asset is the reference since inference and floating point libraries can vary. Use [Kokoro ONNX](https://github.com/thewh1teagle/kokoro-onnx) with [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), voice af_heart. Download kokoro-v1.0.onnx and voices-v1.0.bin from the [model-files-v1.0 release](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) into a private work directory. The generator verifies both hashes. No model weights are distributed here.

```sh
# Run in the directory containing the two downloaded model files.
uv venv --python 3.13
uv pip install kokoro-onnx==0.6.1 onnxruntime==1.32.0 numpy==2.5.5
.venv/bin/python "$REPO/scripts/render_numerals.py" numerals.pcm
shasum -a 256 numerals.pcm
```

All slots passed the one-voiced-region and sequential receipt tests. Offline speech recognition in ten-word groups identified the ordered sequence except for a spelling ambiguity at eighty. Direct playback of 79–81 confirmed eighty. Review any different render before updating the checksum. For regression tests run `cd backend && node --test test/staged.test.mjs` after installing the locked dependencies.

### Selecting one voice for a fragmented request

A partial transcript such as “resume counting where” falls between two complete grammar matches. In the second physical microphone run the provider began speaking during this gap. It produced 80 ms of audio before the complete counted word. There was no additional detector cut. A regression with four early PCM frames reproduced the leak. Dropping every fragment would also lose the start of an unrelated request such as “continue the story”.

A scoped, active count now keeps early provider speech in the existing bounded queue until the transcript seals. A matching plan replaces that queue and the provisional response transcript together. A nonmatching request releases buffered speech. Ordinary questions without an active count retain streaming playback. The tradeoff is waiting for the end of the command before speaking a possible continuation.
