"""Media validation, frame sampling, YOLO inference adapter, annotation and georeferencing."""
from __future__ import annotations

import os
import uuid
from dataclasses import asdict, dataclass
from typing import Protocol

import cv2
import numpy as np

from .geo import CameraMeta, pixel_to_ground

SUPPORTED_CLASSES = {"person", "car", "bus", "truck", "motorcycle", "bicycle", "boat"}
UNSUPPORTED_CLASSES = {"building": "Generic COCO models do not detect buildings; needs an aerial-trained model."}
IMAGE_EXT = {".jpg", ".jpeg", ".png"}
VIDEO_EXT = {".mp4", ".mov", ".avi"}


class MediaError(ValueError):
    pass


class DetectorUnavailable(RuntimeError):
    pass


@dataclass
class Detection:
    cls: str
    confidence: float
    bbox_xyxy: list[float]
    frame_index: int
    timestamp_s: float
    lat: float | None = None
    lon: float | None = None
    georef_status: str = "ungeoreferenced"
    georef_reason: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


class Detector(Protocol):
    def detect(self, frame: np.ndarray, conf: float) -> list[tuple[str, float, list[float]]]: ...


class UltralyticsDetector:
    """Lazy YOLO wrapper. Requires `pip install ultralytics` and weights."""

    def __init__(self, weights: str):
        try:
            from ultralytics import YOLO
        except ImportError as e:  # pragma: no cover - environment dependent
            raise DetectorUnavailable("ultralytics is not installed") from e
        self.model = YOLO(weights)

    def detect(self, frame: np.ndarray, conf: float):  # pragma: no cover - needs weights
        out = []
        res = self.model.predict(frame, conf=conf, verbose=False)[0]
        for b in res.boxes:
            name = res.names[int(b.cls)]
            if name in SUPPORTED_CLASSES:
                out.append((name, float(b.conf), [float(v) for v in b.xyxy[0].tolist()]))
        return out


def sniff_kind(filename: str, head: bytes, size: int, max_image_mb: int, max_video_mb: int) -> str:
    """Validate by extension AND magic bytes, enforce size limits. Returns 'image' or 'video'."""
    ext = os.path.splitext(filename.lower())[1]
    if ext in IMAGE_EXT:
        ok = head.startswith(b"\xff\xd8\xff") or head.startswith(b"\x89PNG\r\n\x1a\n")
        if not ok:
            raise MediaError("file content does not match an image type")
        if size > max_image_mb * 1024 * 1024:
            raise MediaError(f"image exceeds {max_image_mb} MB")
        return "image"
    if ext in VIDEO_EXT:
        ok = head[4:8] == b"ftyp" or head.startswith(b"RIFF")
        if not ok:
            raise MediaError("file content does not match a video type")
        if size > max_video_mb * 1024 * 1024:
            raise MediaError(f"video exceeds {max_video_mb} MB")
        return "video"
    raise MediaError("unsupported file type; use jpg, png, mp4, mov or avi")


def safe_name(ext: str) -> str:
    return f"{uuid.uuid4().hex}{ext.lower()}"  # never trust client filenames


def sample_indices(total: int, fps: float, target_fps: float, max_frames: int) -> list[int]:
    if total <= 0 or fps <= 0 or target_fps <= 0 or max_frames <= 0:
        return []
    step = max(1, round(fps / target_fps))
    return list(range(0, total, step))[:max_frames]


def annotate(frame: np.ndarray, dets: list[Detection]) -> np.ndarray:
    out = frame.copy()
    for d in dets:
        x1, y1, x2, y2 = (int(v) for v in d.bbox_xyxy)
        cv2.rectangle(out, (x1, y1), (x2, y2), (79, 140, 255), 2)
        cv2.putText(out, f"{d.cls} {d.confidence:.2f}", (x1, max(12, y1 - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    return out


def _georef(dets: list[Detection], w: int, h: int, cam: CameraMeta | None) -> None:
    for d in dets:
        cx, cy = (d.bbox_xyxy[0] + d.bbox_xyxy[2]) / 2, (d.bbox_xyxy[1] + d.bbox_xyxy[3]) / 2
        pt, reason = pixel_to_ground(cx, cy, w, h, cam)
        if pt:
            d.lat, d.lon, d.georef_status = pt[0], pt[1], "georeferenced_nadir_flat_terrain"
        else:
            d.georef_reason = reason


def process_image(path: str, out_dir: str, det: Detector, conf: float, cam: CameraMeta | None) -> dict:
    img = cv2.imread(path)
    if img is None:
        raise MediaError("image could not be decoded")
    h, w = img.shape[:2]
    dets = [Detection(c, round(s, 4), [round(v, 1) for v in b], 0, 0.0) for c, s, b in det.detect(img, conf)]
    _georef(dets, w, h, cam)
    out_path = os.path.join(out_dir, safe_name(".jpg"))
    cv2.imwrite(out_path, annotate(img, dets), [cv2.IMWRITE_JPEG_QUALITY, 85])
    return {"kind": "image", "annotated_path": out_path, "frames_processed": 1, "detections": [d.to_dict() for d in dets]}


def process_video(path: str, out_dir: str, det: Detector, conf: float, cam: CameraMeta | None,
                  target_fps: float = 1.0, max_frames: int = 120) -> dict:
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise MediaError("video could not be opened")
    fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    idxs = sample_indices(total, fps, target_fps, max_frames)
    if not idxs:
        cap.release()
        raise MediaError("video has no readable frames")
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    out_path = os.path.join(out_dir, safe_name(".mp4"))
    writer = cv2.VideoWriter(out_path, cv2.VideoWriter_fourcc(*"mp4v"), max(target_fps, 1.0), (w, h))
    all_dets: list[Detection] = []
    for i in idxs:
        cap.set(cv2.CAP_PROP_POS_FRAMES, i)
        ok, frame = cap.read()
        if not ok:
            continue
        dets = [Detection(c, round(s, 4), [round(v, 1) for v in b], i, round(i / fps, 3)) for c, s, b in det.detect(frame, conf)]
        _georef(dets, w, h, cam)  # video: only georeferenced when a static camera meta is supplied
        writer.write(annotate(frame, dets))
        all_dets.extend(dets)
    cap.release()
    writer.release()
    return {"kind": "video", "annotated_path": out_path, "frames_processed": len(idxs), "sampled_every_n_frames": idxs[1] - idxs[0] if len(idxs) > 1 else None, "detections": [d.to_dict() for d in all_dets]}


def summarise(dets: list[dict]) -> dict:
    counts: dict[str, int] = {}
    for d in dets:
        counts[d["cls"]] = counts.get(d["cls"], 0) + 1
    return {
        "counts": counts, "total": len(dets),
        "mean_confidence": round(sum(d["confidence"] for d in dets) / len(dets), 4) if dets else None,
        "georeferenced": sum(d["lat"] is not None for d in dets),
        "ungeoreferenced": sum(d["lat"] is None for d in dets),
        "unsupported_classes": UNSUPPORTED_CLASSES,
    }
