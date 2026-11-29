"""Audit the frozen TESS inputs and select a development window by cadence only."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from astropy.io import fits

from scripts.ar_obs003_pixel_aperture import LC_FROZEN_SHA, describe_aperture
from scripts.ar_obs004_pixel_morphology import TPF_FROZEN_SHA
from scripts.ar_obs005_tessvectors_alignment import parse_lc
from scripts.ar_obs006_quaternion_holdout import ENGINEERING_SHA, load_vector_features
from scripts.ar_obs007_injection_preservation import (
    DURATION, FLANK, assemble_eligible, fixed_events, partition,
)


def preflight(tpf, lc, vectors):
    hashes = {}
    for role, path, expected in (
        ("tpf", tpf, TPF_FROZEN_SHA),
        ("lc", lc, LC_FROZEN_SHA),
        ("vectors", vectors, ENGINEERING_SHA),
    ):
        with path.open("rb") as stream:
            hashes[role] = hashlib.file_digest(stream, "sha256").hexdigest()
        if hashes[role] != expected:
            raise ValueError(f"Checksum mismatch for {role}")

    light_curve = parse_lc(lc)
    with fits.open(lc, memmap=False) as file:
        light_curve["sap_flux"] = np.asarray(file["LIGHTCURVE"].data["SAP_FLUX"], dtype=float)

    with fits.open(tpf, memmap=False) as file:
        observations = file["PIXELS"].data
        cube = observations["FLUX"]
        aperture, _ = describe_aperture(file["APERTURE"].data, cube.shape[1:])
        data = assemble_eligible(
            observations["CADENCENO"], observations["QUALITY"], observations["TIME"],
            cube, aperture, light_curve, load_vector_features(vectors),
        )
    split = partition(len(data["cadences"]))
    development_ids = data["cadences"][:split["train_end"]]
    starts = fixed_events(development_ids)
    if not starts:
        raise ValueError("No complete development window on the fixed cadence schedule")
    start = starts[0]
    return {
        "selection": {"tic": 307210830, "sector": 5, "camera": 4, "ccd": 4},
        "sha256": hashes,
        "counts": data["counts"],
        "window": {
            "first_flank_cadence": int(development_ids[start - FLANK]),
            "first_event_cadence": int(development_ids[start]),
            "last_event_cadence": int(development_ids[start + DURATION - 1]),
            "last_flank_cadence": int(development_ids[start + DURATION + FLANK - 1]),
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("tpf", "lc", "vectors"):
        parser.add_argument(argument, type=Path)
    args = parser.parse_args()
    print(json.dumps(preflight(args.tpf, args.lc, args.vectors), indent=2))
