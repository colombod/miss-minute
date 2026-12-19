# Temporal echo experiment

The [protocol](protocol.md) fixes the detector and gate. The experiment leaves the production app, the GRU and the scalar replay baseline unchanged. A trailing estimate of the largest recent normalized echo error gives each response a different uncertainty envelope. Consecutive candidate windows also share spectral evidence. The detector never looks at a paired control during inference.

## Archived results

The [ledger](../../contracts/evidence/temporal-echo.json) contains 39 controls and 38 mixed tracks. The 77 unique PCM hashes were verified. Each track spans 400 frames of 20 ms. The candidate matched an independent integer decision calculation on all 30,800 frames given the same front-end measurements. Baseline cut times matched the earlier ledger on every track.

| Group | Frozen pairs passing | Candidate pairs passing | Worst candidate decision delay |
|---|---:|---:|---:|
| Training regression | 12/12 | 12/12 | 111 ms |
| Qualified offline | 12/12 | 12/12 | 224 ms |
| Duplex replay | 9/11 | 11/11 | 148 ms |

Zero candidate cuts on 39 controls. Median delay over the 46 qualifying nontraining events was 82.8 ms. A sync pair, two superseded weak-playback pairs and a partial-run control remain diagnostics. Originally muted tracks constrain what can be inferred after a recorded stop. These examples informed the design and cannot establish generalization.

## What the proof covers

[Lean](../../contracts/TemporalEcho.lean) checks the decision predicates, integer accumulator bound and latch logic. [Case proofs](../../contracts/TemporalCases.lean) specialize those predicates to the archived decision inputs. At 1440 ms on duplex control 20, squared similarity fell to 0.498 but the running mean stayed at 0.553. The weak residual could not override the veto. At 4780 ms on duplex mixture 21, similarity was 0.551. Residual energy exceeded predicted energy and the normalized error was 268.18 against a maximum of 1.47 over 41 preceding eligible windows.

The rank bound applies to the retained sample. Overlap, classifier selection and room changes preclude interpreting it as an independent false-alarm probability. Lean assumes the measured inputs. It cannot certify the audio labels, the floating-point feature extraction, ESP32 timing or discrimination between the user and a bystander.

From the repository root, verify without invoking inference or hardware.

```sh
python3 experiments/temporal-echo/verify.py
L=.private/lean-4.36.0-darwin_aarch64/bin/lean
D=.private/temporal-echo
"$L" -R contracts -o "$D/TemporalEcho.olean" contracts/TemporalEcho.lean
LEAN_PATH="$D" "$L" contracts/TemporalCases.lean
```

The hash check requires the private local recordings and original comparison library. Preserve the one-shot lock and the sealed binary. The original build script writes the comparison library.

## Physical test scope

One control and one mixture each for fixtures 20 and 21. Use the existing duplex scorer unchanged, including active control drive, clock alignment, no rebound, matched microphone attenuation and a strict stop upper bound below 300 ms. The Mac plays prerecorded near speech. Electrical output and microphone are captured on the badge clock. This is a local acoustic test with no network conversation.
