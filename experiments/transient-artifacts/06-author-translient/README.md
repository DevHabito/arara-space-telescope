# Arara: author Translient comparison and regression

Inputs: Arara branch research/transient-artifact-benchmark at c65f0dddc63511719926ef50b15fab2b3a9aa5b4 and the authors' [Python repository](https://github.com/ofersp/translient) at 3b7d1aaf5bdf732f36f23b97937b6fb6e186654b ([Springer et al., arXiv:2403.09771](https://arxiv.org/abs/2403.09771)). NumPy 2.3.5. The original runs used isolated working copies.

    OPENBLAS_NUM_THREADS=1 python compare.py PATH_TO_ARARA PATH_TO_TRANSLIENT
    python regression.py PATH_TO_ARARA

The unmodified author z_statistic computes two images. Read their values at the same known nominal source position used by the Arara test. Our harness standardizes the pair by the white-noise covariance of that linear map at that pixel (using the impulse response; checked against direct basis action). This is not the paper's full pipeline, likelihood, or an upstream flux implementation: the brightness columns are Arara's preexisting simplified equal-PSF matched filter and its independent local fit. The brightness decision is held fixed when substituting the motion statistic. See comparison.json for counts, thresholds and paired bootstrap intervals conditional on frozen thresholds. The test reuses the stage-02 generator and exact seeds; this is a new comparator on the original examples, not a fresh validation of the Arara method. Inputs have isolated sources, equal known Gaussian PSFs and known approximate positions. Correlated noise is an intentionally out-of-model stress, with the same frozen white-noise thresholds. No real-data detection rates, causal assignment or global alignment is established.

White holdout, 2,400 per class: pure motion 1,954 fit / 1,548 Translient; mixed motion 1,902 / 1,514; null motion false alerts 28 / 1; flux-only false motion alerts 39 / 26. The methods achieve different realized false-positive rates, so these are results at the stated thresholds, not proof that either is globally superior. The appropriate next comparison includes matched empirical operating points, distinct held-out fields, different PSFs, and a test of the paper's joint likelihood. In the correlated stress, false motion alerts for the flux-only class rose to 119 / 80; the 1% target did not transfer. In the mixed cases, the unchanged Arara flux rule recovered 2,322 (white) and 2,304 (correlated) regardless of motion arm, by design, not as evidence that Translient recovers flux.

## Formal check

Use the Arara-pinned toolchain: Lean v4.35.0. Run `lake env lean -DwarningAsError=true formal/AraraFormal/TranslientInvariants.lean`. The baseline Lean project and the integration of this file in an isolated copy both built. The integer-coordinate model proves polynomial identities: shared PSF-convolved sky cancellation, epoch-exchange symmetry of the numerator and denominator, invariance of squared power for a fixed linear projection, and separation of decision flags. It does not prove floating-point behavior, the calibration target, the published optimality theorem, or behavior on observational data.

## ZTF scope

IRSA returned HTTP 503 twice for the second science cutout. The first science cutout, both masks and the coadd were downloaded, but the designated second epoch was not. Neither registration of the real pair nor injection experiments were run. The preexisting ingestion record is not a detection result.

The [regression record](regression.json) lists the published and reproduced SHA-256 digests. All four pairs matched byte for byte. The [Lean proofs](../../../formal/AraraFormal/TranslientInvariants.lean) are imported by the project; build logs record the baseline and the run with the proofs.
