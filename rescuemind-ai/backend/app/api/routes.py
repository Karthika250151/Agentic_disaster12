"""HTTP layer only: validation, authorisation, persistence. Business logic lives in domain/ and agents/."""
from __future__ import annotations

import csv
import io
import json
import os
import time

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, Response

from ..agents.narrator import make_narrator
from ..agents.orchestrator import run_pipeline
from ..core.config import get_settings
from ..core.security import User, require
from ..domain import detection as det
from ..domain.geo import CameraMeta, extract_camera_meta
from ..domain.prediction import InsufficientDataError, PredictionInput, compute_risk
from ..domain.rescue import Facility, Resources, Zone, allocate, rank_zones
from ..schemas import api as S
from ..services import satellite
from ..services.store import now

router = APIRouter(prefix="/api")


def store(request: Request):
    return request.app.state.store


def _event(request: Request, event_id: str) -> dict:
    ev = store(request).get("events", event_id)
    if not ev:
        raise HTTPException(404, "event not found")
    return ev


# ---- Prediction ---------------------------------------------------------------------------
@router.post("/prediction/analyze")
async def prediction_analyze(body: S.PredictionRequest, request: Request, user: User = Depends(require("analyze"))):
    t0 = time.perf_counter()
    try:
        r = compute_risk(PredictionInput(**body.weather.model_dump()))
    except InsufficientDataError as e:
        raise HTTPException(422, str(e)) from e
    doc = store(request).put("predictions", {
        "created_at": now(), "created_by": user.uid, "event_id": body.event_id, "location_name": body.location_name,
        "data_label": body.data_label, "input": body.weather.model_dump(), "score": r.score, "level": r.level,
        "completeness": r.completeness, "factors": r.factors, "missing": r.missing, "validated": r.validated, "method": r.method,
        "latency_ms": round((time.perf_counter() - t0) * 1000, 2)})
    return doc


@router.get("/prediction/history")
async def prediction_history(request: Request, user: User = Depends(require("read"))):
    return store(request).list("predictions", 100)


# ---- Detection ----------------------------------------------------------------------------
@router.post("/detection/upload", status_code=201)
async def detection_upload(request: Request, file: UploadFile = File(...), user: User = Depends(require("analyze"))):
    s = get_settings()
    limit = max(s.max_image_mb, s.max_video_mb) * 1024 * 1024
    os.makedirs(s.upload_dir, exist_ok=True)
    ext = os.path.splitext((file.filename or "").lower())[1]
    name = det.safe_name(ext if ext in det.IMAGE_EXT | det.VIDEO_EXT else ".bin")
    path = os.path.join(s.upload_dir, name)
    size, head = 0, b""
    try:
        with open(path, "wb") as out:
            while chunk := await file.read(1024 * 1024):  # stream; never load whole file in memory
                if not head:
                    head = chunk[:16]
                size += len(chunk)
                if size > limit:
                    raise det.MediaError("file too large")
                out.write(chunk)
        kind = det.sniff_kind(file.filename or "", head, size, s.max_image_mb, s.max_video_mb)
    except det.MediaError as e:
        if os.path.exists(path):
            os.remove(path)
        raise HTTPException(415 if "type" in str(e) else 413 if "exceeds" in str(e) or "large" in str(e) else 400, str(e)) from e
    media_id = name.split(".")[0]
    store(request).put("media", {"created_at": now(), "owner": user.uid, "kind": kind, "path": path, "size": size}, media_id)
    return {"media_id": media_id, "kind": kind, "size_bytes": size}


@router.post("/detection/analyze")
async def detection_analyze(body: S.DetectionRequest, request: Request, user: User = Depends(require("analyze"))):
    s = get_settings()
    media = store(request).get("media", body.media_id)
    if not media:
        raise HTTPException(404, "media not found")
    try:
        detector = request.app.state.detector_factory(s)
    except det.DetectorUnavailable as e:
        raise HTTPException(503, f"object detector unavailable: {e}") from e
    cam = CameraMeta(**body.camera.model_dump()) if body.camera else None
    cam_info: dict = {"source": "request" if cam else "none"}
    if cam is None and body.use_exif and media["kind"] == "image":
        cam, info = extract_camera_meta(media["path"], body.hfov_deg)
        cam_info = {"source": "exif_xmp" if cam else "none", **info}
    out_dir = os.path.join(s.upload_dir, "annotated")
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.perf_counter()
    try:
        if media["kind"] == "image":
            res = await run_in_threadpool(det.process_image, media["path"], out_dir, detector, body.confidence, cam)
        else:
            res = await run_in_threadpool(det.process_video, media["path"], out_dir, detector, body.confidence, cam, body.target_fps, body.max_frames)
    except det.MediaError as e:
        raise HTTPException(422, str(e)) from e
    res["summary"] = det.summarise(res["detections"])
    doc = store(request).put("detections", {**res, "created_at": now(), "created_by": user.uid, "media_id": body.media_id,
                                            "camera": cam_info, "processing_ms": round((time.perf_counter() - t0) * 1000, 1), "model": s.yolo_weights})
    return {k: v for k, v in doc.items() if k != "annotated_path"}


@router.get("/detection/results/{result_id}")
async def detection_result(result_id: str, request: Request, user: User = Depends(require("read"))):
    d = store(request).get("detections", result_id)
    if not d:
        raise HTTPException(404, "result not found")
    return {k: v for k, v in d.items() if k != "annotated_path"}


@router.get("/detection/results/{result_id}/annotated")
async def detection_annotated(result_id: str, request: Request, user: User = Depends(require("read"))):
    d = store(request).get("detections", result_id)
    if not d or not os.path.exists(d["annotated_path"]):
        raise HTTPException(404, "annotated media not found")
    return FileResponse(d["annotated_path"])


# ---- Satellite / map ----------------------------------------------------------------------
@router.post("/satellite/analyze")
async def satellite_analyze(body: S.SatelliteRequest, user: User = Depends(require("analyze"))):
    w, so, e, n = body.bbox
    if not (-180 <= w < e <= 180 and -90 <= so < n <= 90):
        raise HTTPException(422, "bbox must be [west, south, east, north] with west<east and south<north")
    if body.before_end >= body.after_start:
        raise HTTPException(422, "before period must end before the after period starts")
    return await run_in_threadpool(satellite.analyze, body.bbox, (body.before_start, body.before_end), (body.after_start, body.after_end), get_settings().gee_project)


@router.get("/map/layers")
async def map_layers(request: Request, event_id: str, detection_id: str | None = None, user: User = Depends(require("read"))):
    ev = _event(request, event_id)
    layers = {"event_id": event_id, "data_label": ev.get("data_label", "operator_entered"), "zones": ev["zones"], "facilities": ev["facilities"], "detections": [], "ungeoreferenced_detections": 0}
    if detection_id and (d := store(request).get("detections", detection_id)):
        layers["detections"] = [x for x in d["detections"] if x["lat"] is not None]
        layers["ungeoreferenced_detections"] = sum(x["lat"] is None for x in d["detections"])
    return layers


# ---- Agents / rescue ----------------------------------------------------------------------
def _state(request: Request, ev: dict, detection_id: str | None, sat: str | None, extent: dict | None) -> dict:
    state = {"weather": ev.get("weather"), "zones": ev["zones"], "facilities": ev["facilities"], "resources": ev.get("resources", {})}
    if detection_id:
        d = store(request).get("detections", detection_id)
        if not d:
            raise HTTPException(404, "detection not found")
        state.update(detection_summary=d["summary"], detection_id=detection_id)
    if sat:
        state["satellite"] = {"source": sat}
    for z in state["zones"]:
        if extent and z["id"] in extent:
            z["flood_extent_fraction"] = extent[z["id"]]
    return state


@router.post("/agents/analyze")
async def agents_analyze(body: S.AgentRequest, request: Request, user: User = Depends(require("analyze"))):
    ev = _event(request, body.event_id)
    state = _state(request, ev, body.detection_id, body.satellite_source, body.flood_extent_override)
    result = await run_pipeline(state, make_narrator(get_settings()))
    plan = store(request).put("plans", {"event_id": body.event_id, "created_at": now(), "created_by": user.uid, "status": "PENDING_APPROVAL", "plan": result["plan"], "requires_human_approval": True})
    run = store(request).put("agent_runs", {"event_id": body.event_id, "created_at": now(), "created_by": user.uid, **result, "plan_id": plan["id"]})
    return run


@router.get("/agents/status")
async def agents_status(request: Request, user: User = Depends(require("read"))):
    s = get_settings()
    runs = store(request).list("agent_runs", 1)
    return {"narration": "gemini" if s.gemini_api_key else "template", "orchestrator": "asyncio (parallel: Prediction||Vision; sequential: Damage>Geospatial>Priority>Rescue)", "last_run": runs[0] if runs else None}


@router.post("/rescue/plan", status_code=201)
async def rescue_plan(body: S.PlanRequest, request: Request, user: User = Depends(require("analyze"))):
    ev = _event(request, body.event_id)
    risk = compute_risk(PredictionInput(**(ev.get("weather") or {})))
    zones = [Zone(id=z["id"], name=z["name"], lat=z["lat"], lon=z["lon"], risk_score=z.get("risk_score", risk.score), people_detected=z.get("people_detected", 0),
                  damage_severity=z.get("damage_severity"), damage_source=z.get("damage_source", "unknown"), flood_extent_fraction=z.get("flood_extent_fraction", 0.0), road_accessible=z.get("road_accessible")) for z in ev["zones"]]
    plan = allocate(rank_zones(zones), Resources(**ev.get("resources", {})), [Facility(**f) for f in ev["facilities"]])
    return store(request).put("plans", {"event_id": body.event_id, "created_at": now(), "created_by": user.uid, "status": "PENDING_APPROVAL", "plan": plan, "requires_human_approval": True})


def _decide(request: Request, body, user: User, status: str) -> dict:
    p = store(request).get("plans", body.plan_id)
    if not p:
        raise HTTPException(404, "plan not found")
    if p["status"] != "PENDING_APPROVAL":
        raise HTTPException(409, f"plan already {p['status']}")
    overrides = getattr(body, "allocation_overrides", None) or {}
    for item in p["plan"]:
        if item["zone_id"] in overrides:
            item["allocated"] = {**item["allocated"], **{k: max(0, v) for k, v in overrides[item["zone_id"]].items() if k in item["allocated"]}}
            item["notes"].append("allocation edited by operator")
    p.update(status=status, decided_by=user.uid, decided_at=now(), operator_notes=body.notes)
    store(request).put("plans", p)
    store(request).put("decisions", {"plan_id": p["id"], "event_id": p["event_id"], "decision": status, "operator": user.uid, "notes": body.notes, "created_at": p["decided_at"], "overrides": overrides})
    return p  # approval records a decision only; nothing is dispatched automatically


@router.post("/rescue/approve")
async def rescue_approve(body: S.ApprovalRequest, request: Request, user: User = Depends(require("approve"))):
    return _decide(request, body, user, "APPROVED")


@router.post("/rescue/reject")
async def rescue_reject(body: S.ApprovalRequest, request: Request, user: User = Depends(require("approve"))):
    return _decide(request, body, user, "REJECTED")


@router.get("/rescue/plans")
async def rescue_plans(request: Request, user: User = Depends(require("read"))):
    return store(request).list("plans", 50)


@router.get("/rescue/decisions")
async def rescue_decisions(request: Request, user: User = Depends(require("read"))):
    return store(request).list("decisions", 100)


@router.get("/events")
async def events(request: Request, user: User = Depends(require("read"))):
    return store(request).list("events", 100)


# ---- SOS ----------------------------------------------------------------------------------
@router.post("/sos", status_code=201)
async def sos_submit(body: S.SosRequest, request: Request, user: User = Depends(require("read"))):
    doc = store(request).put("sos", {**body.model_dump(), "status": "Received", "created_at": now(), "reporter": user.uid})
    return {"id": doc["id"], "status": doc["status"], "created_at": doc["created_at"]}  # reporter gets a receipt only


@router.get("/sos")
async def sos_list(request: Request, q: str | None = None, user: User = Depends(require("sos_review"))):
    rows = store(request).list("sos", 500)
    if q:
        ql = q.lower()
        rows = [r for r in rows if ql in json.dumps({k: r[k] for k in ("category", "description", "location_text", "status")}).lower()]
    return rows


@router.patch("/sos/{sos_id}")
async def sos_update(sos_id: str, body: S.SosStatusUpdate, request: Request, user: User = Depends(require("sos_review"))):
    r = store(request).get("sos", sos_id)
    if not r:
        raise HTTPException(404, "report not found")
    r.update(status=body.status, reviewed_by=user.uid, reviewed_at=now())
    return store(request).put("sos", r)


# ---- Reports ------------------------------------------------------------------------------
@router.post("/reports/export")
async def reports_export(body: S.ExportRequest, request: Request, user: User = Depends(require("read"))):
    ev = _event(request, body.event_id)
    dets = (store(request).get("detections", body.detection_id) or {}).get("detections", []) if body.detection_id else []
    plans = [p for p in store(request).list("plans", 50) if p["event_id"] == body.event_id]
    if body.format == "csv":
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["class", "confidence", "frame", "timestamp_s", "lat", "lon", "georef_status", "georef_reason"])
        for d in dets:
            w.writerow([d["cls"], d["confidence"], d["frame_index"], d["timestamp_s"], d["lat"], d["lon"], d["georef_status"], d["georef_reason"]])
        return Response(buf.getvalue(), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="detections.csv"'})
    feats = [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [z["lon"], z["lat"]]}, "properties": {"kind": "zone", **{k: v for k, v in z.items() if k not in ("lat", "lon")}}} for z in ev["zones"]]
    feats += [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [f["lon"], f["lat"]]}, "properties": {"kind": "facility", **{k: v for k, v in f.items() if k not in ("lat", "lon")}}} for f in ev["facilities"]]
    feats += [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [d["lon"], d["lat"]]}, "properties": {"kind": "detection", "class": d["cls"], "confidence": d["confidence"], "georef_status": d["georef_status"]}} for d in dets if d["lat"] is not None]
    gj = {"type": "FeatureCollection", "features": feats, "properties": {"event": ev["name"], "data_label": ev.get("data_label"), "ungeoreferenced_detections": sum(d["lat"] is None for d in dets), "latest_plan_status": plans[0]["status"] if plans else None, "exported_at": now()}}
    return Response(json.dumps(gj), media_type="application/geo+json", headers={"Content-Disposition": 'attachment; filename="rescuemind.geojson"'})
