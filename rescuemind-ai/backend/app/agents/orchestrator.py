"""Six-agent pipeline. Prediction || Vision run in parallel; then Damage -> Geospatial -> Priority -> Rescue.

Each agent: deterministic facts (Python) -> narration (Gemini or template) -> AgentStep.
NOTE: this is a plain-asyncio implementation with the same topology as the ADK design in
docs/architecture.md; google-adk is not wired in (see README "Known limitations").
"""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone

from ..domain.geo import haversine_m
from ..domain.prediction import InsufficientDataError, PredictionInput, compute_risk
from ..domain.rescue import Facility, Resources, Zone, allocate, rank_zones
from .narrator import Narrator


@dataclass
class AgentStep:
    agent: str
    status: str = "pending"  # pending | running | done | failed
    started_at: str = ""
    duration_ms: float = 0.0
    inputs: dict = field(default_factory=dict)
    facts: dict = field(default_factory=dict)
    summary: str = ""
    warnings: list[str] = field(default_factory=list)
    narrative_source: str = ""
    error: str | None = None

    def to_dict(self) -> dict:
        return self.__dict__.copy()


async def _run(name: str, fn, state: dict, narrate: Narrator) -> AgentStep:
    step = AgentStep(agent=name, status="running", started_at=datetime.now(timezone.utc).isoformat())
    t0 = time.perf_counter()
    try:
        step.inputs, step.facts = fn(state)
        text, src = await asyncio.to_thread(narrate, name, step.facts)
        step.summary, step.narrative_source = text.summary, src
        step.warnings = list(dict.fromkeys([*step.facts.get("warnings", []), *text.warnings]))
        step.status = "done"
    except Exception as e:  # noqa: BLE001 - one failing agent must not crash the run
        step.status, step.error = "failed", f"{type(e).__name__}: {e}"
    step.duration_ms = round((time.perf_counter() - t0) * 1000, 1)
    return step


def prediction_agent(state):
    w = state.get("weather") or {}
    try:
        r = compute_risk(PredictionInput(**w))
    except InsufficientDataError as e:
        return {"weather": w}, {"risk": None, "warnings": [f"risk not computed: {e}"]}
    state["risk"] = {"score": r.score, "level": r.level}
    return {"weather": w}, {"score": r.score, "level": r.level, "completeness": r.completeness, "factor_points": {k: v["points"] for k, v in r.factors.items()}, "missing": r.missing, "validated": False, "warnings": ["baseline model, not validated against ground truth"]}


def vision_agent(state):
    s = state.get("detection_summary")
    if not s:
        return {}, {"detections": "none supplied", "warnings": ["no drone detections available"]}
    warns = []
    if s["ungeoreferenced"]:
        warns.append(f"{s['ungeoreferenced']} of {s['total']} detections are ungeoreferenced")
    warns.append("buildings are not detected by the COCO model")
    return {"detection_id": state.get("detection_id")}, {"counts": s["counts"], "mean_confidence": s["mean_confidence"], "warnings": warns}


def damage_agent(state):
    sat = state.get("satellite") or {}
    zones, out = state["zones"], []
    for z in zones:
        if z.get("damage_severity") is not None:
            out.append({"zone": z["id"], "damage": z["damage_severity"], "basis": z.get("damage_source", "observed")})
        elif z.get("flood_extent_fraction"):
            z["damage_severity"], z["damage_source"] = round(min(1.0, z["flood_extent_fraction"] * 0.6), 2), "inferred"
            out.append({"zone": z["id"], "damage": z["damage_severity"], "basis": "inferred from flood extent (heuristic)"})
        else:
            out.append({"zone": z["id"], "damage": None, "basis": "unknown"})
    warns = [] if sat else ["no satellite/before-after evidence supplied; damage is operator-entered or unknown"]
    if sat.get("source") == "sample":
        warns.append("satellite evidence is a labelled SAMPLE dataset, not live observation")
    return {"satellite_source": sat.get("source")}, {"zones": out, "warnings": warns}


def geospatial_agent(state):
    fac = state.get("facilities", [])
    blocked = [z["id"] for z in state["zones"] if z.get("road_accessible") is False]
    unknown = [z["id"] for z in state["zones"] if z.get("road_accessible") is None]
    nearest = {}
    for z in state["zones"]:
        if fac:
            f = min(fac, key=lambda f: haversine_m(z["lat"], z["lon"], f["lat"], f["lon"]))
            nearest[z["id"]] = {"facility": f["name"], "km": round(haversine_m(z["lat"], z["lon"], f["lat"], f["lon"]) / 1000, 2)}
    warns = [f"road status unverified in: {', '.join(unknown)}"] if unknown else []
    return {"facilities": len(fac)}, {"blocked_zones": blocked, "unverified_zones": unknown, "nearest_facility_straight_line": nearest, "warnings": warns}


def _zones(state) -> list[Zone]:
    risk = (state.get("risk") or {}).get("score", 0.0)
    return [Zone(id=z["id"], name=z["name"], lat=z["lat"], lon=z["lon"], risk_score=z.get("risk_score", risk),
                 people_detected=z.get("people_detected", 0), damage_severity=z.get("damage_severity"),
                 damage_source=z.get("damage_source", "unknown"), flood_extent_fraction=z.get("flood_extent_fraction", 0.0),
                 road_accessible=z.get("road_accessible")) for z in state["zones"]]


def priority_agent(state):
    ranked = rank_zones(_zones(state))
    state["ranked"] = ranked
    return {"zones": len(ranked)}, {"ranking": [{"zone": r.zone.name, "score": r.score, "why": r.reasons} for r in ranked], "warnings": []}


def rescue_agent(state):
    fac = [Facility(**f) for f in state.get("facilities", [])]
    res = Resources(**state.get("resources", {}))
    plan = allocate(state["ranked"], res, fac)
    state["plan"] = plan
    warns = [n for p in plan for n in p["notes"]]
    return {"resources": state.get("resources", {})}, {"zones_planned": len(plan), "requires_human_approval": True, "warnings": warns + ["plan is advisory: no dispatch occurs without operator approval"]}


async def run_pipeline(state: dict, narrate: Narrator) -> dict:
    t0 = time.perf_counter()
    state = {**state, "zones": [dict(z) for z in state["zones"]]}
    parallel = await asyncio.gather(_run("Prediction Agent", prediction_agent, state, narrate), _run("Vision Agent", vision_agent, state, narrate))
    steps = list(parallel)
    for name, fn in (("Damage Assessment Agent", damage_agent), ("Geospatial Agent", geospatial_agent), ("Priority Agent", priority_agent), ("Rescue Planning Agent", rescue_agent)):
        s = await _run(name, fn, state, narrate)
        steps.append(s)
        if s.status == "failed":
            break  # downstream agents depend on this one
    return {"steps": [s.to_dict() for s in steps], "plan": state.get("plan", []), "risk": state.get("risk"), "total_ms": round((time.perf_counter() - t0) * 1000, 1), "complete": all(s.status == "done" for s in steps) and len(steps) == 6}
