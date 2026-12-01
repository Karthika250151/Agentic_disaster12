import asyncio

from app.agents.narrator import template_narrator
from app.agents.orchestrator import run_pipeline
from app.services.store import DEMO_EVENT


def _state():
    return {"weather": DEMO_EVENT["weather"], "zones": DEMO_EVENT["zones"], "facilities": DEMO_EVENT["facilities"], "resources": DEMO_EVENT["resources"]}


def test_pipeline_runs_six_agents_in_order_with_human_gate():
    out = asyncio.run(run_pipeline(_state(), template_narrator))
    names = [s["agent"] for s in out["steps"]]
    assert set(names[:2]) == {"Prediction Agent", "Vision Agent"}
    assert names[2:] == ["Damage Assessment Agent", "Geospatial Agent", "Priority Agent", "Rescue Planning Agent"]
    assert out["complete"] and out["plan"][0]["rank"] == 1
    rescue = out["steps"][-1]
    assert rescue["facts"]["requires_human_approval"] is True


def test_unknowns_are_surfaced_not_invented():
    out = asyncio.run(run_pipeline(_state(), template_narrator))
    vision = next(s for s in out["steps"] if s["agent"] == "Vision Agent")
    assert any("no drone detections" in w for w in vision["warnings"])
    damage = next(s for s in out["steps"] if s["agent"] == "Damage Assessment Agent")
    assert any(z["basis"].startswith("inferred") for z in damage["facts"]["zones"])


def test_failed_agent_stops_downstream():
    bad = {"weather": None, "zones": [{"id": "z", "name": "Z"}], "facilities": [], "resources": {}}  # missing lat/lon
    out = asyncio.run(run_pipeline(bad, template_narrator))
    assert not out["complete"] and any(s["status"] == "failed" for s in out["steps"])
