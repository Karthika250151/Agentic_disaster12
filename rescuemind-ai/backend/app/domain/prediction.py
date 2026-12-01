"""Transparent, configurable flood-risk model (baseline; NOT validated against ground truth).

Raw physical units are converted to 0..1 indices by saturating reference values
before weighting. Missing factors are excluded and the remaining weights are
renormalised; `completeness` reports how much of the model was actually used.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

DEFAULT_WEIGHTS: dict[str, float] = {
    "rainfall": 0.30,
    "forecast": 0.30,
    "elevation": 0.20,
    "history": 0.20,
    "satellite": 0.0,  # opt-in: set >0 to include a satellite flood-fraction indicator
}
# Saturation references (value at which the index reaches 1.0). Tunable per region.
DEFAULT_REFERENCES: dict[str, float] = {
    "rainfall_mm_24h": 200.0,
    "forecast_mm_72h": 300.0,
    "elevation_safe_m": 100.0,  # at/above this elevation, vulnerability is 0
    "history_events": 10.0,  # flood events in the reference window (e.g. 10 years)
}
LEVELS = ((75.0, "CRITICAL"), (50.0, "HIGH"), (25.0, "MODERATE"), (0.0, "LOW"))


class InsufficientDataError(ValueError):
    """Raised when fewer than two weighted factors are available."""


@dataclass(frozen=True)
class PredictionInput:
    rainfall_mm_24h: float | None = None
    forecast_mm_72h: float | None = None
    elevation_m: float | None = None
    historical_flood_events: int | None = None
    satellite_flood_fraction: float | None = None  # 0..1


@dataclass
class PredictionResult:
    score: float
    level: str
    completeness: float
    factors: dict[str, dict] = field(default_factory=dict)
    missing: list[str] = field(default_factory=list)
    weights_used: dict[str, float] = field(default_factory=dict)
    method: str = "baseline_weighted_index"
    validated: bool = False  # never True without an evaluation against labelled data


def _clean(name: str, v: float | int | None, *, minimum: float | None, maximum: float | None = None):
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or math.isnan(v) or math.isinf(v):
        raise ValueError(f"{name} must be a finite number")
    if minimum is not None and v < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    if maximum is not None and v > maximum:
        raise ValueError(f"{name} must be <= {maximum}")
    return float(v)


def normalise(inp: PredictionInput, refs: dict[str, float] | None = None) -> dict[str, float | None]:
    r = {**DEFAULT_REFERENCES, **(refs or {})}
    rain = _clean("rainfall_mm_24h", inp.rainfall_mm_24h, minimum=0, maximum=2000)
    fc = _clean("forecast_mm_72h", inp.forecast_mm_72h, minimum=0, maximum=3000)
    elev = _clean("elevation_m", inp.elevation_m, minimum=-500, maximum=9000)
    hist = _clean("historical_flood_events", inp.historical_flood_events, minimum=0, maximum=1000)
    sat = _clean("satellite_flood_fraction", inp.satellite_flood_fraction, minimum=0, maximum=1)

    def clamp(x: float) -> float:
        return max(0.0, min(1.0, x))

    return {
        "rainfall": None if rain is None else clamp(rain / r["rainfall_mm_24h"]),
        "forecast": None if fc is None else clamp(fc / r["forecast_mm_72h"]),
        "elevation": None if elev is None else clamp(1.0 - elev / r["elevation_safe_m"]),
        "history": None if hist is None else clamp(hist / r["history_events"]),
        "satellite": sat,
    }


def classify(score: float) -> str:
    for threshold, name in LEVELS:
        if score >= threshold:
            return name
    return "LOW"


def compute_risk(
    inp: PredictionInput,
    weights: dict[str, float] | None = None,
    refs: dict[str, float] | None = None,
) -> PredictionResult:
    w = {**DEFAULT_WEIGHTS, **(weights or {})}
    if any(v < 0 for v in w.values()):
        raise ValueError("weights must be non-negative")
    idx = normalise(inp, refs)
    active = {k: w[k] for k, v in idx.items() if v is not None and w.get(k, 0) > 0}
    if len(active) < 2:
        raise InsufficientDataError("at least two weighted factors are required")
    total_w = sum(active.values())
    full_w = sum(v for v in w.values() if v > 0)
    score = 100.0 * sum(active[k] * idx[k] for k in active) / total_w
    factors = {
        k: {
            "index": round(idx[k], 4),
            "weight": round(active[k] / total_w, 4),
            "points": round(100.0 * active[k] * idx[k] / total_w, 2),
        }
        for k in active
    }
    missing = [k for k, v in w.items() if v > 0 and idx.get(k) is None]
    score = round(min(100.0, max(0.0, score)), 2)
    return PredictionResult(
        score=score, level=classify(score), completeness=round(total_w / full_w, 4),
        factors=factors, missing=missing, weights_used={k: round(v / total_w, 4) for k, v in active.items()},
    )
