import os
import tempfile

import cv2
import numpy as np
import pytest

from app.domain import detection as D
from app.domain.geo import CameraMeta


class StubDetector:
    """Deterministic stand-in so pipeline mechanics (sampling, annotation, georef) are tested without weights."""

    def detect(self, frame, conf):
        h, w = frame.shape[:2]
        return [("person", 0.9, [w * 0.5 - 5, h * 0.5 - 5, w * 0.5 + 5, h * 0.5 + 5])]


def test_sample_indices():
    assert D.sample_indices(300, 30, 1, 120) == list(range(0, 300, 30))
    assert len(D.sample_indices(10_000, 30, 1, 5)) == 5
    assert D.sample_indices(0, 30, 1, 5) == []


def test_media_validation():
    assert D.sniff_kind("a.jpg", b"\xff\xd8\xff\xe0", 10, 20, 150) == "image"
    with pytest.raises(D.MediaError):
        D.sniff_kind("a.jpg", b"MZ\x90\x00", 10, 20, 150)  # exe renamed to jpg
    with pytest.raises(D.MediaError):
        D.sniff_kind("a.exe", b"MZ", 10, 20, 150)
    with pytest.raises(D.MediaError):
        D.sniff_kind("a.png", b"\x89PNG\r\n\x1a\n", 30 * 1024 * 1024, 20, 150)


def test_image_pipeline_annotates_and_georeferences_only_with_camera():
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "x.png")
        cv2.imwrite(p, np.zeros((200, 400, 3), np.uint8))
        no_cam = D.process_image(p, d, StubDetector(), 0.3, None)
        assert no_cam["detections"][0]["georef_status"] == "ungeoreferenced" and no_cam["detections"][0]["lat"] is None
        cam = CameraMeta(13.0, 80.2, 100, 0, 90)
        with_cam = D.process_image(p, d, StubDetector(), 0.3, cam)
        det = with_cam["detections"][0]
        assert det["lat"] == pytest.approx(13.0, abs=1e-6) and det["georef_status"].startswith("georeferenced")
        assert os.path.exists(with_cam["annotated_path"])
        s = D.summarise(with_cam["detections"])
        assert s["counts"] == {"person": 1} and "building" in s["unsupported_classes"]


def test_video_is_frame_sampled():
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "v.mp4")
        w = cv2.VideoWriter(p, cv2.VideoWriter_fourcc(*"mp4v"), 10, (64, 48))
        for _ in range(50):
            w.write(np.zeros((48, 64, 3), np.uint8))
        w.release()
        res = D.process_video(p, d, StubDetector(), 0.3, None, target_fps=1, max_frames=100)
        assert 4 <= res["frames_processed"] <= 6  # ~5 of 50 frames, not all
        assert os.path.exists(res["annotated_path"])
