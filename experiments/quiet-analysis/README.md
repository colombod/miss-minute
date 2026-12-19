# Quiet-room interruption diagnosis

Five diagnostic checks, no retraining, thresholds changed, new sound or hardware. [Measurements](../../contracts/evidence/quiet-analysis.json) and [state comparisons](../../contracts/evidence/quiet-history.json) use the [physical ledger](../../contracts/evidence/temporal-quiet.json). All diagnostic delays below are classifier decisions. They exclude render and codec time.

## 1. Was speech present and synchronized?

All four speech clips aligned on the ADC clock. The two arrivals in each fixture had offsets agreeing within one sample. Identical near and far sources were verified by digest against earlier full-length captures from badge-fit 20 and drive-recapture 21. Pair 20 first moved from 1503.46 to 1761.54 ms. Pair 21 second moved from 4725 to 4752.38 ms. Electrical playback alignment changed by at most five samples. The relative overlap changed, particularly on 20. The earlier unmuted recordings allow comparison over the full 300 ms.

## 2. Did echo cancellation erase the voice?

For the first 300 ms, subtract the lag-aligned speaker-only mic from the mixed mic to estimate the added source. This includes any room differences. Both problem windows precede mute. Electrical reference differences were under 1.4 RMS counts. Compare these estimates with the actual fixed FIR residual in PCM RMS.

| Event | Earlier added source | Quiet added source | Quiet FIR residual | Residual above control error |
|---|---:|---:|---:|---:|
| 20 first | 183 | 268 | 272 | 14.3 dB |
| 21 second | 395 | 394 | 398 | 17.2 dB |

There is no sign of gross loss. Frequency-specific masking remains possible. Pair 21's added source fell from 807 to 354 to 24 RMS across successive 60 ms windows as speaker leakage rose from 96 to 641 to 1022. A short opening was followed by very little speech energy.

## 3. Where did the time go?

The frozen C++ model needs three consecutive 20 ms frames scoring at least 0.85. On 20 first, frames 10–15 scored .714, .636, .848, .947, .984, .984. It qualified at 298.46 ms. The command followed 10 ms later and the electrical stop upper bound was 328.46 ms. This event also failed the minimum sustained drive check. On 21 second, the first five scores were .221, .757, .841, .869, .757. Only one crossed. The echo check never saw a candidate. The reference drive ratio of .495 exceeded the .10 requirement.

## 4. Separate overlap from acoustic history

As a diagnostic reconstruction, add the estimated source from 100 ms before onset through 300 ms after it to the quiet control at each observed position. Preserve source gain and each destination's frame alignment. This changes playback context and framing together. The reconstructed first 20 response reproduces the delay only for the quiet source at the quiet position (298 ms vs 137–158 ms for the other three combinations). All four reconstructions detect 21 second within 68 ms. These use control history, which lacks the previous interruption.

## 5. Isolate the GRU's remembered state

Replace only the 48 hidden values before a frame, then process the exact original quiet audio with unchanged weights and FIR. The same-run control is a diagnostic donor, unavailable in a real conversation.

| Donor and insertion point | 20 first | 21 second |
|---|---:|---:|
| Original | 298 ms | Miss |
| Same control at response start | 298 ms | 68 ms |
| Earlier mixture 300 ms before onset frame | 298 ms | 68 ms |
| Earlier mixture at onset frame | 138 ms | 68 ms |
| Same control at onset frame | 278 ms | 68 ms |

For 21, history from before the second response was sufficient to explain the miss in replay. The evidence cannot distinguish the effects of earlier speech, mute, silence and other acoustics on that state. For 20, recent context matters. A response reset alone cannot be assumed to fix both. No zero-state reset was tested. The training set had 12 paired examples, with all 24 starts between 1492 and 1537 ms relative to each 3.6 s segment. This leaves timing and prior interruptions poorly covered. It does not prove that the model learned a timer.

## Delivery decision

The test-only path uses MINUTE_FROZEN_DUPLEX. Keep the existing app unchanged. A well-driven missed second interruption blocks a reliability claim. A low-drive test phase is poor evidence for further tuning. The next candidate should separate persistent echo calibration from response-scoped speech classification, explicitly preserving already ongoing speech across a boundary. Use one predeclared comparison on the archived corpus and independent full-duplex sequences with naturally varied entry times. Include clean controls, second interruptions after actual mute and speech crossing a response boundary. Do not select settings on these two examples. If the miss persists or false cuts return, stop work on this classifier variant. Report weak-drive trials separately and retain them in the ledger.

The trace library is compiled from trace.cpp with the same compiler flags and include paths as the temporal experiment. The scripts use the private paired-intent runner and require the original sealed inputs. Each evidence output is exclusive-create.
