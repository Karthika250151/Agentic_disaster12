from app.domain.rescue import Facility, Resources, Zone, allocate, rank_zones

Z = [
    Zone("a", "A", 13.0, 80.2, risk_score=80, people_detected=30, damage_severity=0.6, damage_source="observed", flood_extent_fraction=0.7, road_accessible=False),
    Zone("b", "B", 13.01, 80.21, risk_score=40, people_detected=2, flood_extent_fraction=0.1, road_accessible=True),
    Zone("c", "C", 13.02, 80.22, risk_score=60, people_detected=10, road_accessible=None),
]
F = [Facility("h1", "H1", "hospital", 13.0, 80.21, verified=True), Facility("h2", "H2", "hospital", 13.0, 80.2, verified=False), Facility("s1", "S1", "shelter", 13.02, 80.2, capacity=1, verified=True)]


def test_ranking_orders_by_score_and_explains():
    r = rank_zones(Z)
    assert [x.zone.id for x in r] == ["a", "c", "b"]
    assert any("blocked" in s for s in r[0].reasons) and any("damage unknown" in s for s in r[1].reasons)


def test_allocation_respects_limits_and_flags_shortfall():
    plan = allocate(rank_zones(Z), Resources(teams=3, vehicles=1, boats=1, medical_kits=1), F)
    assert sum(p["allocated"]["teams"] for p in plan) <= 3
    assert sum(p["allocated"]["boats"] for p in plan) <= 1
    assert plan[0]["allocated"]["boats"] == 1 and plan[0]["allocated"]["vehicles"] == 0  # blocked road: boat, no road vehicle
    assert any("shortfall" in n for p in plan for n in p["notes"])


def test_prefers_verified_facility_and_never_claims_verified_route():
    plan = allocate(rank_zones(Z), Resources(teams=9, vehicles=9, boats=9, medical_kits=99), F)
    assert plan[0]["facility"]["id"] == "h1"  # verified chosen over closer unverified h2
    assert all(p["route"]["verified"] is False for p in plan if p["route"])
    assert "unsafe" in plan[0]["route"]["status"] or "blocked" in plan[0]["route"]["status"]


def test_invalid_risk_rejected():
    import pytest
    with pytest.raises(ValueError):
        rank_zones([Zone("x", "X", 0, 0, risk_score=150)])
