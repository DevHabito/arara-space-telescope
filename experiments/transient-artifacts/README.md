# Separating apparent motion from brightness changes

This is the synthetic follow-up to Q3 in [the research questions](../../docs/RESEARCH_QUESTIONS_2026-11-20.md). It is independent of the M38B recovery status and of the transit light-curve work.

1. [Equal-PSF pilot](01-equal-psf-pilot/README.md): the experimental motion penalty removed many false brightness alerts but also suppressed real brightness changes in mixed cases.
2. [Separate brightness and motion flags](02-separate-flux-motion/README.md): fitting both effects separately recovered more mixed cases, but correlated pixels broke the white-noise calibration.
3. [Horizontal covariance](03-horizontal-noise/README.md): a one-direction correction helped when the simulated correlation was horizontal but missed diagonal noise.
4. [Two-dimensional covariance](04-2d-noise/README.md): compare threshold transfer and independently noise-matched thresholds, with paired held-out controls.
5. [Public ZTF ingestion](05-ztf-ingestion/README.md): verified separate science epochs, their pixel masks and sky-coordinate overlap. No detector results yet.
6. [Author Translient comparison](06-author-translient/README.md): paired synthetic results, exact regression of stages 01–04, Lean checks, and the observational download failure.

The comparator uses a simplified equal-PSF statistic or a local parametric fit, depending on the stage. The only claim here concerns the configured synthetic cases. No end-to-end survey detection, observational validation, or external endorsement is claimed. The independent stages use different operating points; rates should be compared within a stage.

References: [Zackay, Ofek & Gal-Yam (2016)](https://doi.org/10.3847/0004-637X/830/1/27), [Springer et al. (2024)](https://arxiv.org/abs/2403.09771).
