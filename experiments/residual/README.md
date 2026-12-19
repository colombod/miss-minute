# Residual speech detector — offline gate failed

One calibration and one training run from scratch. The [protocol](protocol.md) was fixed before training. The streaming [C++ front end](front.cpp) uses simultaneous badge microphone and electrical reference samples. It never uses the matching control recording at inference. The 384-tap filter estimates speaker leakage, then the GRU classifies the residual using both raw channels and a bandwise estimate of ordinary prediction error. This fixed calibration has only been evaluated in one room at one volume.

[Fit record](../../contracts/evidence/residual-fit.json) · [Decisions and measurements](../../contracts/evidence/residual-validation.json) · [Frozen weights](residual.npz)

| Pair | First ms | Second ms | Outcome |
|---|---:|---:|---|
|13|67|67|Pass|
|14|102|82|Pass|
|15|83|103|Pass|
|16|83|63|Pass|
|17|miss|84|Speaker-only start at 4780 ms and mixture start at 1060 ms, 456 ms before speech. The 55-frame rearm prevents another decision at first onset.|
|18|74|74|Pass|
|19|—|—|Insufficient playback|
|20|157|97|Pass|
|21|—|—|Insufficient playback|
|22|73|84|Third start at 6480 ms inside the second excerpt after a long quiet interval|
|23|224|184|Pass|
|24|94|54|Pass|

Eight of twelve pairs passed. Of ten valid pairs, eight were clean. The original eight regression pairs went from three to four strict passes. On their verified events, 11/12 were timely compared with 8/12 previously. This comparison includes changes in training set, loss, initialization and acoustic features. It cannot isolate the effect of the echo filter. Pairs 13–16 were outside this fit but used by an earlier model. No untouched evaluation population is claimed.

The model produced a decision on 19 of 20 verified events, all under 300 ms. Median 83.1 ms, maximum 223.7 ms among detections. No physical stop was measured. Two invalid pairs remain failures. Even excluding those, false starts prevent qualification. There was no additional fit, no target execution and no paid call.

The first header export failed on the scalar bias before validation. Only the array section count was corrected. The original weights were retained. Synthetic cancellation, frame causality and 6,400-frame GRU parity passed before one replay. The ESP32-S3 object cross-compiled offline with IDF 5.5.4, 88,109 bytes text and constants, 4 bytes initialized data and 12,496 bytes BSS. CPU time and available headroom in firmware remain unknown.

Run `python3 experiments/residual/verify.py` from the repository root for a read-only evidence check. The verifier accounts for the one exporter correction when checking the original fit digest. Raw recordings remain private.
