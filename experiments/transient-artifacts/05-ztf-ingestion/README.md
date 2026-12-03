# ZTF real-background ingestion smoke test

This is an ingestion and coordinate-geometry check, not a transient benchmark. It follows the [IRSA cutout API example](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_api.html) and [IRSA product naming documentation](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_metadata.html). The public archive returned two distinct science epochs on separate nights, with matching field 535, r filter, CCD 11, quadrant 3 and zero exposure INFOBITS. The second exposure was selected as the earliest later **night** in a metadata search covering April 10–19, 2018 with those keys, at the official example coordinates. Zero INFOBITS does not replace the pixel masks.

## Reproduce

Use Python 3.12, Astropy 8.0.3, and NumPy 2.5.5. Download the files using the following examples:

```sh
root=https://irsa.ipac.caltech.edu/ibe/data/ztf/products
args='center=255.57691,12.28378&size=50arcsec&gzip=false'
a="$root/sci/2018/0411/467847/ztf_20180411467847_000535_zr_c11_o_q3"
b="$root/sci/2018/0414/474537/ztf_20180414474537_000535_zr_c11_o_q3"
ref="$root/ref/000/field000535/zr/ccd11/q3/ztf_000535_zr_c11_q3_refimg.fits"
curl -fLsS "${a}_sciimg.fits?$args" -o smoke.fits
curl -fLsS "${a}_mskimg.fits?$args" -o first-mask.fits
curl -fLsS "${b}_sciimg.fits?$args" -o second.fits
curl -fLsS "${b}_mskimg.fits?$args" -o second-mask.fits
curl -fLsS "$ref?$args" -o ref.fits
python verify_cutouts.py > ingest.json
```

Both science images opened, their masks matched their own pixel grids, and 2,453/2,500 centers from the first epoch mapped inside the second; 2,398/2,550 mapped in the other direction. Coordinates came from the archived celestial WCS, without resampling or fitting stars. The two raw pixel grids differ. The reported nominal pixel-coordinate difference is not a measurement of residual alignment error. The coadded reference is a geometry-only check: constituent-exposure independence is unverified and the reference must not be used as an independent observation. The logged Astropy warning concerns the old RADECSYS keyword; coordinate evaluation completed.

Before testing the detector: register distinct epochs and propagate pixel masks through the same interpolation used for zero-offset and shifted controls. Estimate photometric scaling and separate epoch PSFs from clean stars outside these tiny stamps. Reserve this field for engineering only. Freeze thresholds on calibration fields, evaluate on distinct fields, and report false brightness alerts alongside mixed-case brightness recovery. Test a single-source displacement separately from a global registration perturbation. Use proper subtraction plus upstream TRANSLIENT as a comparator only after verifying its PSF, flux and coordinate conventions. No injections or detection scores are reported in this step.
