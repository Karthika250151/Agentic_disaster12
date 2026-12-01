"""Geospatial maths: distance, nadir image-to-ground projection, EXIF/XMP metadata, error evaluation.

Projection assumptions (stated, not hidden): camera pointing straight down (nadir),
flat terrain, height above ground known, negligible lens distortion. Anything else
=> the detection is reported as UNGEOREFERENCED rather than guessed.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass

EARTH_R = 6_371_008.8  # metres


@dataclass(frozen=True)
class CameraMeta:
    lat: float
    lon: float
    altitude_agl_m: float  # height above ground, NOT above sea level
    heading_deg: float  # 0 = north, clockwise; direction of image "up"
    hfov_deg: float
    pitch_deg: float = -90.0  # -90 = straight down


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_R * math.asin(math.sqrt(a))


def offset_latlon(lat: float, lon: float, north_m: float, east_m: float) -> tuple[float, float]:
    dlat = math.degrees(north_m / EARTH_R)
    dlon = math.degrees(east_m / (EARTH_R * math.cos(math.radians(lat))))
    return lat + dlat, lon + dlon


def valid_camera(cam: CameraMeta | None, max_tilt_deg: float = 5.0) -> str | None:
    """Return None if usable, else the reason projection is not defensible."""
    if cam is None:
        return "no camera metadata"
    if not (-90 <= cam.lat <= 90 and -180 <= cam.lon <= 180):
        return "invalid GPS coordinates"
    if cam.altitude_agl_m <= 0:
        return "height above ground unknown"
    if not (1 <= cam.hfov_deg < 180):
        return "invalid field of view"
    if abs(abs(cam.pitch_deg) - 90.0) > max_tilt_deg:
        return f"camera not nadir (pitch {cam.pitch_deg} deg)"
    return None


def pixel_to_ground(px: float, py: float, width: int, height: int, cam: CameraMeta | None):
    """Project a pixel to (lat, lon). Returns (None, reason) when not defensible."""
    reason = valid_camera(cam)
    if reason:
        return None, reason
    assert cam is not None
    footprint_w = 2 * cam.altitude_agl_m * math.tan(math.radians(cam.hfov_deg) / 2)
    gsd = footprint_w / width  # metres per pixel (square pixels assumed)
    right = (px - width / 2) * gsd
    fwd = (height / 2 - py) * gsd
    h = math.radians(cam.heading_deg)
    north = fwd * math.cos(h) - right * math.sin(h)
    east = fwd * math.sin(h) + right * math.cos(h)
    return offset_latlon(cam.lat, cam.lon, north, east), None


def evaluate_positional_error(pairs: list[tuple[tuple[float, float], tuple[float, float]]]) -> dict:
    """pairs = [((pred_lat, pred_lon), (true_lat, true_lon)), ...]. Mean = sum(errors)/n."""
    errs = sorted(haversine_m(p[0], p[1], t[0], t[1]) for p, t in pairs)
    n = len(errs)
    if n == 0:
        return {"n": 0, "mean_m": None, "median_m": None, "max_m": None, "within_10m_fraction": None}
    return {
        "n": n,
        "mean_m": round(sum(errs) / n, 3),
        "median_m": round(errs[n // 2] if n % 2 else (errs[n // 2 - 1] + errs[n // 2]) / 2, 3),
        "max_m": round(errs[-1], 3),
        "within_10m_fraction": round(sum(e <= 10 for e in errs) / n, 4),
    }


def _dms(vals, ref) -> float:
    d, m, s = (float(x) for x in vals)
    out = d + m / 60 + s / 3600
    return -out if ref in ("S", "W") else out


def extract_camera_meta(image_path: str, hfov_deg: float | None = None) -> tuple[CameraMeta | None, dict]:
    """Read GPS (EXIF) and DJI-style XMP (RelativeAltitude, FlightYawDegree, GimbalPitchDegree).
    Returns (CameraMeta | None, details). Missing pieces are reported, never invented."""
    from PIL import Image

    details: dict = {"gps": False, "agl": False, "heading": False, "pitch": False, "hfov": hfov_deg is not None}
    try:
        with Image.open(image_path) as im:
            gps = im.getexif().get_ifd(0x8825)
    except Exception:  # noqa: BLE001 - unreadable metadata is a normal case
        return None, details
    if not gps or 2 not in gps or 4 not in gps:
        return None, details
    lat, lon = _dms(gps[2], gps.get(1, "N")), _dms(gps[4], gps.get(3, "E"))
    details["gps"] = True
    with open(image_path, "rb") as f:
        blob = f.read(512_000)

    def xmp(tag: str) -> float | None:
        m = re.search(rb"drone-dji:" + tag.encode() + rb'="?([+-]?[0-9.]+)', blob)
        return float(m.group(1)) if m else None

    agl, yaw, pitch = xmp("RelativeAltitude"), xmp("FlightYawDegree"), xmp("GimbalPitchDegree")
    details.update(agl=agl is not None, heading=yaw is not None, pitch=pitch is not None)
    if agl is None or yaw is None or hfov_deg is None:
        details["note"] = "GPS found but altitude AGL / heading / FOV incomplete: detections stay ungeoreferenced"
        return None, {**details, "lat": lat, "lon": lon}
    return CameraMeta(lat, lon, agl, yaw % 360, hfov_deg, pitch if pitch is not None else -90.0), details
