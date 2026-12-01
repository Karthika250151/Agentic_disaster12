import pytest

from app.domain.prediction import InsufficientDataError, PredictionInput, classify, compute_risk


def test_known_score_and_weights():
    r = compute_risk(PredictionInput(rainfall_mm_24h=100, forecast_mm_72h=150, elevation_m=20, historical_flood_events=5))
    # 100*(0.3*.5 + 0.3*.5 + 0.2*.8 + 0.2*.5) = 56
    assert abs(r.score - 56.0) < 0.01 and r.level == "HIGH" and r.completeness == 1.0 and r.validated is False


def test_missing_factor_renormalises_and_is_reported():
    r = compute_risk(PredictionInput(rainfall_mm_24h=100, forecast_mm_72h=150, elevation_m=20))
    assert abs(r.score - 57.5) < 0.01  # 100*0.46/0.8
    assert r.missing == ["history"] and abs(r.completeness - 0.8) < 1e-6


def test_raw_units_are_normalised_not_used_as_percent():
    big = compute_risk(PredictionInput(rainfall_mm_24h=1500, forecast_mm_72h=2000, elevation_m=-10, historical_flood_events=50))
    assert big.score == 100.0  # saturates at 1.0 per factor, never exceeds 100


@pytest.mark.parametrize("score,level", [(0, "LOW"), (24.99, "LOW"), (25, "MODERATE"), (49.9, "MODERATE"), (50, "HIGH"), (74.9, "HIGH"), (75, "CRITICAL"), (100, "CRITICAL")])
def test_classification_boundaries(score, level):
    assert classify(score) == level


def test_validation_and_insufficient_data():
    with pytest.raises(ValueError):
        compute_risk(PredictionInput(rainfall_mm_24h=-1, forecast_mm_72h=10))
    with pytest.raises(ValueError):
        compute_risk(PredictionInput(rainfall_mm_24h=float("nan"), forecast_mm_72h=10))
    with pytest.raises(InsufficientDataError):
        compute_risk(PredictionInput(rainfall_mm_24h=10))


def test_configurable_weights_change_result():
    inp = PredictionInput(rainfall_mm_24h=200, forecast_mm_72h=0, elevation_m=100, historical_flood_events=0)
    default = compute_risk(inp).score  # 30% weight on saturated rainfall only
    rain_heavy = compute_risk(inp, weights={"rainfall": 0.9, "forecast": 0.1, "elevation": 0, "history": 0}).score
    assert default == 30.0 and rain_heavy == 90.0
    with pytest.raises(InsufficientDataError):  # one active factor is not enough
        compute_risk(inp, weights={"rainfall": 1, "forecast": 0, "elevation": 0, "history": 0})
