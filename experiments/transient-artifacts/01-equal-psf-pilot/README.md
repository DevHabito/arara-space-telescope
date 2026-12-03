# Arara: synthetic image-subtraction pilot

Run `python pilot.py` in this directory with NumPy 2.3.5. The checked-in output for this package is `result.json`. Run from this directory because the script hashes the filter source.

## Comparison

Compare peak absolute ZOGY matched-filter score, in the equal-PSF specialization, against the same peak minus 0.75 times the radial standardized motion statistic at a known reference coordinate. The motion filter is an independent equal-PSF implementation of the small-displacement statistic from Springer et al. (2024), https://arxiv.org/abs/2403.09771. The penalty is an experimental decision rule, not a decision rule from that paper. This does not execute the upstream code or replicate its complete pipeline.

Each split contains 2,400 independent pairs per class: no change, flux only, displacement only, and both. In each 32x32 pair, the two images have the same circular Gaussian PSF and independent Gaussian background noise. Displacements use a grid from 0.05 to 0.5 pixel, with random angles and subpixel initial positions. This models local apparent displacement, not full-field alignment. Flux limits, noise levels, PSF widths and seeds are in the script. The noiseless checks verify the flux peak location and the motion response direction.

Select the thresholds on the calibration flux-only cases to recover 90% there and then apply them unchanged to the holdout. Both rules use identical pairs. Paired bootstrap intervals quantify holdout variability at the fixed calibration thresholds; they do not include recalibration uncertainty. Null rates are per tested patch, not per image or per survey.

## Interpretation

At this operating point the motion penalty cut displacement-only false alerts and retained flux-only sensitivity, but reduced the mixed-case alert rate substantially. It is not suitable as an automatic veto. The null alert rate is also high under this permissive operating point. The next test should separate motion and flux decisions, explicitly route mixed/ambiguous cases to review, and assess practical false-alert budgets on a new synthetic holdout before trying real images with held-out fields. No performance on real images or blind full-frame searches is claimed.
