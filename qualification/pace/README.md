# Paced speech diagnosis

One local shadow capture, no paid call. The original 12 kHz speaker loopback was interpolated to 24 kHz with the gain measured on an independent previous capture. Playback used seconds 52–61 without a prompt, then 24–33 with an acoustic question. Microphone and speaker reference were recorded synchronously while actions were suppressed. Frozen history decisions were replayed on the host. The hardware scores agree within 0.000001. Private recordings remain outside Git. The original operator scripts require private staging and are not an automated hardware runner.

The unprompted proposal maps to 60,604.7 ms, within one frame of the live block at 60,600 ms. The original time was quantized to 20 ms. The new run establishes a repeatable speaker-only trigger. It cannot rule out room sound in the original call. All three triggering frames had strong echo tracking but novelty overrode it. The residual correlated positively with both predicted echo and its centered square. The same correlations had mixed signs with the genuine prompt, which triggered in 259.125 ms. Its onset relative to playback was 142 ms earlier than in the live test. The original 1,122 ms delay was not reproduced.

The single candidate treats a novel tracking vote as provisional when all three frames are strongly explained by the reference. Veto only if residual covariance with both predicted echo and its square is positive in all three frames and the aligned sum beats every whole-millisecond circular shift inside the 20 ms frames for each signal. Release the latch on veto before any mute or relay request. Use the existing history and thresholds. No training or retries. Reject on any loss of the 73 prior timely events, any control cut, any cut on the replayed 24 or a missed or late genuine question. Physical timing and zero pauses are separate requirements.

## Candidate replay

One run preserved all 90 archived cut lists including 73 timely events and zero control cuts. The paired replay vetoed the proposed cut at 16,220 ms and accepted the question at 25,920 ms. This removes the observed cause of permanent cancellation before the mute and request are published. It does not roll back a cancellation once emitted. The additional history stores 1,440 floats. The classifier, weights and decision thresholds are unchanged.

[Replay result](../../contracts/evidence/pace-candidate.json) · [Decision model](../../contracts/PaceCommit.lean)

The isolated pace simulator uses the existing synthesized number clips at one second intervals. It does not send the live audio recordings to Vercel. Only the lab trace capacity changes from 2,400 to 5,400 frames for this 108-second exchange. The offline simulator exercised the five inputs with 76 frames of transport lag. A generated number may have been queued ahead of the actual speaker. Physical scoring requires DAC receipts, reference alignment and an exact sequence of heard numbers.
