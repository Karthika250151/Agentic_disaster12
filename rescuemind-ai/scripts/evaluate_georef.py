"""Georeferencing error evaluation on a SYNTHETIC ground-truth set.

What this measures: error of the projection math under injected, stated sensor noise
(GPS, heading, altitude). It does NOT measure real-world accuracy; that needs surveyed
ground control points from real flights. Results are written to docs/evaluation-georef.json.
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from app.domain.geo import CameraMeta, evaluate_positional_error, offset_latlon, pixel_to_ground  # noqa: E402

W, H = 4000, 3000


def run(n=500, gps_sigma_m=2.0, heading_sigma_deg=2.0, alt_sigma_frac=0.02, seed=7):
    rng = random.Random(seed)
    pairs = []
    for _ in range(n):
        true = CameraMeta(13.0 + rng.uniform(-0.01, 0.01), 80.2 + rng.uniform(-0.01, 0.01), rng.uniform(60, 120), rng.uniform(0, 360), 84.0)
        px, py = rng.uniform(0, W), rng.uniform(0, H)
        truth, _ = pixel_to_ground(px, py, W, H, true)  # ground truth for the synthetic target
        la, lo = offset_latlon(true.lat, true.lon, rng.gauss(0, gps_sigma_m), rng.gauss(0, gps_sigma_m))
        noisy = CameraMeta(la, lo, true.altitude_agl_m * (1 + rng.gauss(0, alt_sigma_frac)), (true.heading_deg + rng.gauss(0, heading_sigma_deg)) % 360, true.hfov_deg)
        pred, _ = pixel_to_ground(px, py, W, H, noisy)
        pairs.append((pred, truth))
    return evaluate_positional_error(pairs)


if __name__ == "__main__":
    out = {"dataset": "synthetic (seeded, n=500)", "noise": {"gps_sigma_m": 2.0, "heading_sigma_deg": 2.0, "altitude_sigma_fraction": 0.02},
           "assumptions": "nadir camera, flat terrain, no lens distortion", "result": run(),
           "limitations": "Synthetic: validates projection math only. Real-world error will be larger (terrain relief, gimbal tilt, lens distortion, GPS/RTK quality). Target of <=10 m is NOT claimed for real flights."}
    path = os.path.join(os.path.dirname(__file__), "..", "docs", "evaluation-georef.json")
    json.dump(out, open(path, "w"), indent=2)
    print(json.dumps(out, indent=2))
