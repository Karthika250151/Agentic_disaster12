"""Persistence adapters: in-memory (default) and Firestore (STORE_BACKEND=firestore)."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Protocol


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Store(Protocol):
    def put(self, coll: str, doc: dict, doc_id: str | None = None) -> dict: ...
    def get(self, coll: str, doc_id: str) -> dict | None: ...
    def list(self, coll: str, limit: int = 100) -> list[dict]: ...


class MemoryStore:
    def __init__(self) -> None:
        self._d: dict[str, dict[str, dict]] = {}

    def put(self, coll, doc, doc_id=None):
        doc = {**doc, "id": doc_id or doc.get("id") or uuid.uuid4().hex}
        self._d.setdefault(coll, {})[doc["id"]] = doc
        return doc

    def get(self, coll, doc_id):
        return self._d.get(coll, {}).get(doc_id)

    def list(self, coll, limit=100):
        return list(self._d.get(coll, {}).values())[-limit:][::-1]


class FirestoreStore:  # pragma: no cover - requires GCP credentials
    def __init__(self, project: str | None) -> None:
        from google.cloud import firestore

        self.db = firestore.Client(project=project)

    def put(self, coll, doc, doc_id=None):
        doc = {**doc, "id": doc_id or doc.get("id") or uuid.uuid4().hex}
        self.db.collection(coll).document(doc["id"]).set(doc)
        return doc

    def get(self, coll, doc_id):
        s = self.db.collection(coll).document(doc_id).get()
        return s.to_dict() if s.exists else None

    def list(self, coll, limit=100):
        from google.cloud import firestore

        q = self.db.collection(coll).order_by("created_at", direction=firestore.Query.DESCENDING).limit(limit)
        return [d.to_dict() for d in q.stream()]


def make_store(settings) -> Store:
    return FirestoreStore(settings.gcp_project) if settings.store_backend == "firestore" else MemoryStore()


DEMO_EVENT = {
    "id": "demo-chennai-001", "name": "SIMULATED: Adyar basin flood scenario (Chennai)", "data_label": "simulated",
    "created_by": "system", "created_at": "2026-01-01T00:00:00+00:00",
    "weather": {"rainfall_mm_24h": 140, "forecast_mm_72h": 210, "elevation_m": 8, "historical_flood_events": 6},
    "zones": [
        {"id": "z1", "name": "Velachery (sim)", "lat": 12.9815, "lon": 80.2180, "people_detected": 24, "flood_extent_fraction": 0.7, "road_accessible": False},
        {"id": "z2", "name": "Adyar (sim)", "lat": 13.0067, "lon": 80.2570, "people_detected": 12, "flood_extent_fraction": 0.4, "damage_severity": 0.5, "damage_source": "observed"},
        {"id": "z3", "name": "Pallikaranai (sim)", "lat": 12.9340, "lon": 80.2170, "people_detected": 5, "flood_extent_fraction": 0.3, "road_accessible": None},
    ],
    "facilities": [
        {"id": "f1", "name": "Demo Hospital A", "kind": "hospital", "lat": 13.0100, "lon": 80.2300, "verified": False, "source": "simulated"},
        {"id": "f2", "name": "Demo Shelter B", "kind": "shelter", "lat": 12.9700, "lon": 80.2400, "capacity": 200, "verified": False, "source": "simulated"},
    ],
    "resources": {"teams": 4, "vehicles": 3, "boats": 2, "medical_kits": 10},
}
