# AR-OBS008 development pilot

This pilot begins on the AR-OBS007 branch at `a88af6c`. The immediate question
is whether pixel patterns or pointing measurements distinguish a star-specific
dimming from an instrumental event with the same summed aperture flux.

## Verified inputs

L 98-59 (TIC 307210830), TESS Sector 5, Camera 4, CCD 4. The public target
pixel file, light curve and camera quaternion CSV match the three archived
AR-OBS007-P02 SHA-256 values. The existing join yielded 17,025 eligible cadences
and reconstructed SAP using 21 aperture pixels with maximum relative discrepancy
of 1.203e-7. The first complete window on the fixed AR-OBS007 development
schedule spans CADENCENO 152452–152487, with a 12-cadence event at 152464–152475.
No experimental score on that real window enters this report.

## Matched synthetic frames

A noiseless 11 × 11 fixture combines two Gaussian source images and a constant
background. The transit attenuates only the target component by 0.5%. Pointing
perturbations mix two discrete image positions within an exposure. The local
gain perturbation changes all incident light modeled on one pixel. The mixed
case dims the target while it is displaced. The artifact amplitude is selected
to match each left-hand event in summed aperture flux.

| Pair | Absolute aperture mismatch | RMS pixel difference |
| --- | ---: | ---: |
| Transit vs. pointing | 7.11e-13 | 3.876 |
| Transit vs. local gain loss | 7.67e-13 | 2.410 |
| Transit with drift vs. drift alone | 2.09e-12 | 3.915 |

Values are in fixture flux units. The CLI emits both event-minus-baseline
images for each pair. The exact pointing template and displacement are supplied
by the simulator. Subtracting their contribution recovers the injected 0.5%
target depth to floating-point precision, which checks the diagnostic wiring
with oracle inputs. The fixture has no noise or fitted pointing model, so its
pixel differences do not measure detection power on TESS.

## Formal limit

Lean 4 v4.35.0 checks equality of the entire pixel window and telemetry under
two causes when target flux and gain enter only as a product. This requires the
gain perturbation to scale the entire target footprint proportionally, with
the same additive offset and the same telemetry in both cases. A detector
change that also affects independently observed background or neighboring
sources can break that equality. The theorem implies identical outputs for any
deterministic mapping of the identical observations.

## Reproduction

```sh
lean formal/AraraFormal/EventAttribution.lean
python -m unittest discover -s tests -p 'test_ar_obs008_matched_events.py' -v
python -m scripts.ar_obs008_matched_events
python -m scripts.ar_obs008_preflight PATH_TO_TPF PATH_TO_LC PATH_TO_VECTORS
```

The next development stage is to estimate a target-specific pixel response on
the real cutout and test it with both astrophysical and instrumental injections.
An independent target/sector evaluation and a physical origin-attribution
claim remain outside these checks.
