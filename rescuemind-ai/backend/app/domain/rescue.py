"""Deterministic zone prioritisation and resource allocation. No LLM involvement.

Routes here are straight-line ESTIMATES. Real road routing needs the Google Routes API
plus verified road-status data; until then every route is marked `verified: False`.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .geo import haversine_m

PRIORITY_WEIGHTS = {"risk": 0.30, "people": 0.25, "damage": 0.20, "flood_extent": 0.15, "access": 0.10}
PEOPLE_REFERENCE = 50  # detected people at which the people index saturates
PEOPLE_PER_TEAM = 10


@dataclass(frozen=True)
class Zone:
    id: str
    name: str
    lat: float
    lon: float
    risk_score: float  # 0..100
    people_detected: int = 0
    damage_severity: float | None = None  # 0..1, None = unknown
    damage_source: str = "unknown"  # observed | inferred | unknown
    flood_extent_fraction: float = 0.0  # 0..1
    road_accessible: bool | None = None  # None = unknown


@dataclass(frozen=True)
class Facility:
    id: str
    name: str
    kind: str  # hospital | shelter
    lat: float
    lon: float
    capacity: int | None = None
    verified: bool = False
    source: str = "simulated"


@dataclass(frozen=True)
class Resources:
    teams: int = 0
    vehicles: int = 0
    boats: int = 0
    medical_kits: int = 0


@dataclass
class RankedZone:
    zone: Zone
    score: float
    reasons: list[str] = field(default_factory=list)


def rank_zones(zones: list[Zone]) -> list[RankedZone]:
    ranked: list[RankedZone] = []
    for z in zones:
        if not 0 <= z.risk_score <= 100:
            raise ValueError(f"zone {z.id}: risk_score out of range")
        w = PRIORITY_WEIGHTS
        people = min(z.people_detected / PEOPLE_REFERENCE, 1.0)
        dmg = 0.0 if z.damage_severity is None else z.damage_severity
        access = 1.0 if z.road_accessible is False else 0.5 if z.road_accessible is None else 0.0
        score = 100 * (
            w["risk"] * z.risk_score / 100 + w["people"] * people + w["damage"] * dmg
            + w["flood_extent"] * z.flood_extent_fraction + w["access"] * access
        )
        reasons = [f"flood risk {z.risk_score:.0f}/100"]
        if z.people_detected:
            reasons.append(f"{z.people_detected} people detected")
        if z.damage_severity is not None:
            reasons.append(f"damage {z.damage_severity:.2f} ({z.damage_source})")
        else:
            reasons.append("damage unknown")
        if z.flood_extent_fraction:
            reasons.append(f"{z.flood_extent_fraction:.0%} of zone flooded")
        reasons.append({True: "road access confirmed", False: "road access blocked/unsafe", None: "road access unverified"}[z.road_accessible])
        ranked.append(RankedZone(z, round(score, 2), reasons))
    return sorted(ranked, key=lambda r: (-r.score, r.zone.id))


def nearest_facility(z: Zone, facilities: list[Facility], kind: str) -> tuple[Facility | None, float | None]:
    pool = [f for f in facilities if f.kind == kind]
    verified = [f for f in pool if f.verified]
    pool = verified or pool  # prefer verified; fall back (flagged by caller)
    if not pool:
        return None, None
    best = min(pool, key=lambda f: haversine_m(z.lat, z.lon, f.lat, f.lon))
    return best, haversine_m(z.lat, z.lon, best.lat, best.lon)


def allocate(ranked: list[RankedZone], res: Resources, facilities: list[Facility]) -> list[dict]:
    left = {"teams": res.teams, "vehicles": res.vehicles, "boats": res.boats, "medical_kits": res.medical_kits}
    plan: list[dict] = []
    for rank, r in enumerate(ranked, start=1):
        z = r.zone
        needs_people = z.people_detected > 0 or r.score >= 50
        need = {
            "teams": max(1, math.ceil(z.people_detected / PEOPLE_PER_TEAM)) if needs_people else 0,
            "boats": 1 if (z.flood_extent_fraction >= 0.5 or z.road_accessible is False) and needs_people else 0,
            "vehicles": 1 if needs_people and z.road_accessible is not False else 0,
            "medical_kits": math.ceil(z.people_detected / 5) if (z.damage_severity or 0) >= 0.5 else 0,
        }
        got = {k: min(v, left[k]) for k, v in need.items()}
        for k, v in got.items():
            left[k] -= v
        kind = "hospital" if (z.damage_severity or 0) >= 0.5 or z.people_detected > 0 else "shelter"
        fac, dist = nearest_facility(z, facilities, kind)
        notes: list[str] = []
        if any(got[k] < need[k] for k in need):
            notes.append("resource shortfall: " + ", ".join(f"{k} {got[k]}/{need[k]}" for k in need if got[k] < need[k]))
        if fac and not fac.verified:
            notes.append(f"facility '{fac.name}' is not verified ({fac.source})")
        if fac and fac.capacity is not None and fac.kind == "shelter" and fac.capacity < z.people_detected:
            notes.append("shelter capacity below detected people")
        route = None
        if fac and dist is not None:
            route = {
                "mode": "straight_line_estimate", "distance_m": round(dist), "verified": False,
                "status": "blocked_or_unsafe_by_road: use water/air access" if z.road_accessible is False
                else "road status unverified: confirm before dispatch",
                "alternative": None,
            }
        plan.append({
            "rank": rank, "zone_id": z.id, "zone_name": z.name, "priority_score": r.score,
            "reasons": r.reasons, "needed": need, "allocated": got, "facility": None if not fac else {
                "id": fac.id, "name": fac.name, "kind": fac.kind, "verified": fac.verified, "source": fac.source,
                "lat": fac.lat, "lon": fac.lon},
            "route": route, "notes": notes,
        })
    return plan
