"""Satellite adapter. Uses Earth Engine (Sentinel-1 SAR change detection) when configured,
otherwise returns a clearly labelled SAMPLE dataset. Never presents sample data as live."""
from __future__ import annotations

import json
import os

DATA_DIR = os.environ.get("DATA_DIR", os.path.join(os.path.dirname(__file__), "..", "..", "..", "data"))
SAMPLE_PATH = os.path.join(DATA_DIR, "sample_geojson", "flood_extent_sample.geojson")


def sample_result(reason: str) -> dict:
    with open(SAMPLE_PATH, encoding="utf-8") as f:
        gj = json.load(f)
    return {"source": "sample", "live": False, "note": f"SAMPLE DATA, not a live observation ({reason})", "flood_extent_geojson": gj,
            "stats": {"flooded_area_km2": gj["properties"]["flooded_area_km2"], "method": "precomputed sample"}}


def analyze(bbox: list[float], before: tuple[str, str], after: tuple[str, str], gee_project: str | None) -> dict:
    if not gee_project:
        return sample_result("GEE_PROJECT not configured")
    try:  # pragma: no cover - needs Earth Engine credentials; UNVERIFIED against live service
        import ee

        ee.Initialize(project=gee_project)
        region = ee.Geometry.Rectangle(bbox)

        def vv(rng):
            return (ee.ImageCollection("COPERNICUS/S1_GRD").filterBounds(region).filterDate(*rng)
                    .filter(ee.Filter.eq("instrumentMode", "IW"))
                    .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV")).select("VV").median())

        b, a = vv(before), vv(after)
        flood = a.lt(-15).And(a.subtract(b).lt(-3)).selfMask()  # open water + >3 dB backscatter drop
        area = flood.multiply(ee.Image.pixelArea()).reduceRegion(ee.Reducer.sum(), region, 30, maxPixels=1e9).getInfo()
        km2 = round(next(iter(area.values()), 0) / 1e6, 3)
        return {"source": "earth_engine_sentinel1", "live": True, "note": "Sentinel-1 GRD VV change detection; thresholds unvalidated",
                "stats": {"flooded_area_km2": km2, "method": "VV<-15dB and delta<-3dB, 30 m"}, "flood_extent_geojson": None}
    except Exception as e:  # noqa: BLE001
        return sample_result(f"Earth Engine failed: {type(e).__name__}")
