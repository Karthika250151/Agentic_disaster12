"""Environment-driven configuration. No secrets are hardcoded; see .env.example."""
from __future__ import annotations

import os
from dataclasses import dataclass, field


def _bool(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in {"1", "true", "yes"}


@dataclass(frozen=True)
class Settings:
    # "dev" accepts `Bearer dev:<ROLE>:<uid>` tokens (local only). "firebase" verifies ID tokens.
    auth_mode: str = field(default_factory=lambda: os.environ.get("AUTH_MODE", "dev"))
    store_backend: str = field(default_factory=lambda: os.environ.get("STORE_BACKEND", "memory"))
    cors_origins: tuple[str, ...] = field(
        default_factory=lambda: tuple(
            o.strip() for o in os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()
        )
    )
    upload_dir: str = field(default_factory=lambda: os.environ.get("UPLOAD_DIR", "./.uploads"))
    max_image_mb: int = field(default_factory=lambda: int(os.environ.get("MAX_IMAGE_MB", "20")))
    max_video_mb: int = field(default_factory=lambda: int(os.environ.get("MAX_VIDEO_MB", "150")))
    gemini_api_key: str | None = field(default_factory=lambda: os.environ.get("GEMINI_API_KEY"))
    gemini_model: str = field(default_factory=lambda: os.environ.get("GEMINI_MODEL", "gemini-2.0-flash"))
    gee_project: str | None = field(default_factory=lambda: os.environ.get("GEE_PROJECT"))
    yolo_weights: str = field(default_factory=lambda: os.environ.get("YOLO_WEIGHTS", "yolov8n.pt"))
    rate_limit_per_min: int = field(default_factory=lambda: int(os.environ.get("RATE_LIMIT_PER_MIN", "120")))
    gcp_project: str | None = field(default_factory=lambda: os.environ.get("GOOGLE_CLOUD_PROJECT"))
    seed_demo: bool = field(default_factory=lambda: _bool("SEED_DEMO", True))


def get_settings() -> Settings:
    return Settings()
