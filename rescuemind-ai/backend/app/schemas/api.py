"""Pydantic request models. Extra fields are rejected; ranges mirror the domain validation."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class WeatherIn(Strict):
    rainfall_mm_24h: float | None = Field(None, ge=0, le=2000)
    forecast_mm_72h: float | None = Field(None, ge=0, le=3000)
    elevation_m: float | None = Field(None, ge=-500, le=9000)
    historical_flood_events: int | None = Field(None, ge=0, le=1000)
    satellite_flood_fraction: float | None = Field(None, ge=0, le=1)


class PredictionRequest(Strict):
    event_id: str | None = Field(None, max_length=64)
    location_name: str = Field("Unspecified", max_length=120)
    weather: WeatherIn
    data_label: Literal["real", "simulated", "sample", "operator_entered"] = "operator_entered"


class CameraIn(Strict):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    altitude_agl_m: float = Field(gt=0, le=2000)
    heading_deg: float = Field(ge=0, lt=360)
    hfov_deg: float = Field(ge=1, lt=180)
    pitch_deg: float = Field(-90.0, ge=-90, le=0)


class DetectionRequest(Strict):
    media_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    confidence: float = Field(0.35, ge=0.05, le=0.95)
    target_fps: float = Field(1.0, gt=0, le=10)
    max_frames: int = Field(120, ge=1, le=600)
    camera: CameraIn | None = None
    use_exif: bool = True
    hfov_deg: float | None = Field(None, ge=1, lt=180)


class SatelliteRequest(Strict):
    bbox: list[float] = Field(min_length=4, max_length=4)  # west, south, east, north
    before_start: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    before_end: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    after_start: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    after_end: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")


class AgentRequest(Strict):
    event_id: str = Field(max_length=64)
    detection_id: str | None = Field(None, max_length=64)
    satellite_source: Literal["sample", "earth_engine_sentinel1"] | None = None
    flood_extent_override: dict[str, float] | None = None  # zone_id -> 0..1 (operator-entered)


class PlanRequest(Strict):
    event_id: str = Field(max_length=64)
    detection_id: str | None = None


class ApprovalRequest(Strict):
    plan_id: str = Field(max_length=64)
    notes: str = Field("", max_length=2000)
    allocation_overrides: dict[str, dict[str, int]] | None = None  # zone_id -> {teams, boats, ...}


class SosRequest(Strict):
    category: Literal["medical", "trapped", "missing", "shelter", "supplies", "other"]
    severity: Literal["low", "medium", "high", "critical"]
    description: str = Field(min_length=5, max_length=2000)
    lat: float | None = Field(None, ge=-90, le=90)
    lon: float | None = Field(None, ge=-180, le=180)
    location_text: str = Field("", max_length=200)
    contact: str = Field("", max_length=120)  # voluntary


class SosStatusUpdate(Strict):
    status: Literal["Received", "Under Review", "Verified", "Assigned", "Resolved"]


class ExportRequest(Strict):
    event_id: str = Field(max_length=64)
    format: Literal["geojson", "csv"]
    detection_id: str | None = None
