# 2D covariance benchmark

Run `python covariance_2d.py` in this directory with NumPy 2.3.5. The program runs three deterministic sanity checks before simulating source pairs and writes `result.json` after each evaluation regime. The checked-in JSON contains counts rather than simulated images.

The earlier horizontal correction failed to handle diagonal correlations. Here the correction estimates a full two-dimensional noise spectrum from 384 independent blank stamps for each simulated regime, then applies its inverse square root to both the image and the fit templates. An independent set of blank stamps checks residual sample correlation. The local fit and the two separate flags from the previous experiment are retained. No source location offset, flux change, or class label is used by the estimator.

The simulated regimes are strong horizontal MA(1) noise and moderate diagonal MA(1) noise. Compare uncorrected and 2D-corrected fits on identical held-out pairs, first with thresholds transferred from a white-noise calibration and then with each fit calibrated separately on an independent lot with matching noise. Calibration targets no more than 0.6% false alarms on each relevant negative class, leaving headroom for a 1% holdout target. Each final class has 3,600 independent pairs. The corrected and uncorrected columns are ordered as uncorrected flux, uncorrected motion, corrected flux, corrected motion. The paired bootstrap quantifies flux-rate differences conditional on the frozen thresholds. Wilson intervals are pointwise and do not account for multiple comparisons.

The data are synthetic, stationary, and periodic at the noise stencil boundary. The fit assumes an isolated source, a known approximate neighborhood, a known equal PSF within the image pair, and a supplied marginal noise scale. The pre-estimated blank spectrum and empirical matching controls are available by construction; whether they transfer across instruments, fields, epochs, and noise regimes remains open. This is not the upstream TRANSLIENT implementation, a blind search, or a validation on observational data.

## Held-out results

| Noise | Calibration | False brightness alerts, displacement only (raw → 2D) | Brightness recovered, mixed (raw → 2D) |
| --- | --- | --- | --- |
| Strong horizontal | White noise | 143 → 23 / 3,600 | 3,434 → 3,247 / 3,600 |
| Moderate diagonal | White noise | 77 → 18 / 3,600 | 3,446 → 3,327 / 3,600 |
| Strong horizontal | Noise-matched | 25 → 23 / 3,600 | 3,245 → 3,250 / 3,600 |
| Moderate diagonal | Noise-matched | 16 → 15 / 3,600 | 3,322 → 3,303 / 3,600 |

With white-noise thresholds, each corrected brightness negative control had a pointwise 95% upper bound below 1%, conditional on the fitted spectrum and frozen thresholds. This does not imply the same bound for the motion flag, across all controls jointly, or for real fields. With matched calibration, the paired interval for the horizontal mixed-case brightness difference included zero (about -0.14 to +0.42 percentage points); the diagonal difference favored the uncorrected fit in this run (about -0.94 to -0.11 points for corrected minus raw). Correcting covariance helped threshold transfer from white-noise calibration, but did not improve mixed-case brightness recovery over the noise-matched baseline in these regimes. Whitened blank lag dropped from 0.422 to 0.004 (horizontal) and from 0.313 to 0.001 (diagonal).

Keep both methods for the next evaluation. The next distinction to test is whether a spectrum estimated from blank regions of one field preserves calibration on another field, without tuning either method on its test injections.
