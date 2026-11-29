"""Development-only, noiseless pilot for aperture-matched counterfactual events."""

import json

import numpy as np


def aperture_flux(image, aperture):
    return float(image[aperture].sum())


def matched_fraction(required_loss, maximum_loss):
    if not 0 < required_loss <= maximum_loss:
        raise ValueError("Requested loss is outside this perturbation's range")
    return required_loss / maximum_loss


def run_fixture():
    rows, cols = np.indices((11, 11))
    target = 1000 * np.exp(-((rows - 5) ** 2 + (cols - 5) ** 2) / 2)
    neighbor = 150 * np.exp(-((rows - 5) ** 2 + (cols - 7) ** 2) / 2)
    field = target + neighbor
    # A discrete one-column displacement. A fraction is mixed in to model a
    # mean over an exposure spent at two pointing positions.
    shifted_target = np.zeros_like(target)
    shifted_target[:, 1:] = target[:, :-1]
    shifted_field = np.zeros_like(field)
    shifted_field[:, 1:] = field[:, :-1]
    shift = shifted_field - field
    aperture = (rows - 5) ** 2 + (cols - 5) ** 2 <= 5
    background = 12.0
    baseline = field + background
    depth = 0.005
    transit = baseline - depth * target

    def flux(image):
        return aperture_flux(image, aperture)

    transit_loss = flux(baseline) - flux(transit)
    pointing = matched_fraction(transit_loss, -flux(shift))
    local = np.zeros_like(field)
    # A detector gain change here acts on all incident light at that pixel.
    local[5, 5] = baseline[5, 5]
    sensitivity = matched_fraction(transit_loss, flux(local))

    drift = 0.15
    target_during_drift = target + drift * (shifted_target - target)
    mixed = baseline + drift * shift - depth * target_during_drift
    larger_drift = matched_fraction(flux(baseline) - flux(mixed), -flux(shift))

    return aperture, baseline, shift, [
        ("transit_vs_pointing", transit, baseline + pointing * shift, 0.0, pointing, target),
        ("transit_vs_gain", transit, baseline - sensitivity * local, 0.0, 0.0, target),
        ("mixed_vs_pointing", mixed, baseline + larger_drift * shift,
         drift, larger_drift, target_during_drift),
    ]


def summarize():
    aperture, baseline, shift, cases = run_fixture()
    results = {}
    for name, left, right, left_pointing, right_pointing, target in cases:
        differences = left - right
        # Oracle geometry and pointing are known in this fixture. This checks
        # the estimator wiring under exact conditions, not fitted performance.
        detrended = left - left_pointing * shift
        recovered = (
            aperture_flux(baseline - detrended, aperture) / aperture_flux(target, aperture)
        )
        results[name] = {
            "aperture_flux_mismatch": abs(aperture_flux(differences, aperture)),
            "rms_pixel_difference": float(np.sqrt(np.mean(differences ** 2))),
            "left_depth_fraction": recovered,
            "left_pointing_explained_loss": -left_pointing * aperture_flux(shift, aperture),
            "right_pointing_explained_loss": -right_pointing * aperture_flux(shift, aperture),
            "left_event_minus_baseline_image": (left - baseline).tolist(),
            "right_event_minus_baseline_image": (right - baseline).tolist(),
        }
    return results


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2))
