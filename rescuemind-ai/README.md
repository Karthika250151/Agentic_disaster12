# RescueMind AI — Predict. Detect. Prioritize. Rescue.

Flood-focused disaster assessment platform: risk prediction → early warning → drone detection (YOLO) → georeferencing →
six-agent reasoning → rescue prioritisation → **human approval** → GeoJSON/CSV export.

## Honest status (read first)
This repository was generated in a sandbox with **no network access**. What was and was not verified:

| Area | Status |
|---|---|
| Domain logic (prediction, geo projection, rescue ranking, detection pipeline, agent orchestration) | **Executed**: 34 test cases pass (see `docs/testing.md`) |
| Georeferencing error evaluation | **Executed** on a *synthetic* set: `docs/evaluation-georef.json` |
| FastAPI routes, auth, Pydantic schemas, `tests/test_api.py` | Written, **not run** (fastapi/pydantic unavailable in the sandbox). Run `pytest` locally. |
| React frontend, Vitest, Playwright | Written, **not compiled or run** (no npm registry access). Run `npm run typecheck` first and expect to fix small type errors. |
| YOLO inference | Adapter written; needs `ultralytics` + weights. API returns 503 if unavailable. No fake detections are produced. |
| Gemini narration | Adapter + Pydantic validation written; falls back to labelled template text without `GEMINI_API_KEY`. Untested against the live API. |
| Earth Engine (Sentinel-1) | Adapter written, **unverified**. Without `GEE_PROJECT` the API returns a labelled SAMPLE polygon. |
| Google Maps | Loads when `VITE_GOOGLE_MAPS_API_KEY` is set; otherwise a labelled schematic plot + data table. Untested. |
| Firestore / Firebase Auth / Cloud Run / Hosting | Adapters and `scripts/deploy.sh` written, **never deployed**. |
| Google ADK | **Not integrated.** The orchestrator is plain `asyncio` with the same topology (Prediction‖Vision → Damage → Geospatial → Priority → Rescue). |
| Cloud Storage, Routes API, Cloud Monitoring | **Not implemented.** Uploads go to local disk; routes are straight-line estimates marked unverified. |
| Real flood data | None bundled. Demo event is labelled **SIMULATED**. |

## Quick start
```bash
# Backend
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
AUTH_MODE=dev SEED_DEMO=true uvicorn app.main:app --reload      # http://localhost:8000/docs
pytest --cov=app

# Frontend (second terminal)
cd frontend && cp .env.example .env && npm install
npm run typecheck && npm test && npm run dev                   # http://localhost:5173
```
Sign in with any user name and role (dev mode only). Demo flow: **Prediction → Agents → Rescue → Approve → Reports**.
For drone detection install `ultralytics` (already in requirements) and set `YOLO_WEIGHTS`; supply your own nadir drone media.

## Deploy (Google Cloud)
Enable Cloud Run, Firestore, Secret Manager, Firebase Auth/Hosting, Cloud Build. Store `gemini-api-key` in Secret Manager, set custom claim
`role` on users (`firebase_admin.auth.set_custom_user_claims`), then `PROJECT=<id> ./scripts/deploy.sh`.
Never run a shared deployment with `AUTH_MODE=dev`.

## Layout
`backend/app/{domain,agents,services,api,schemas,core}` — business logic is in `domain/` and `agents/`, independent of HTTP.
`frontend/src/{pages,components,layouts,hooks,services,types}` · `docs/` · `scripts/` · `data/`.
See `docs/architecture.md`, `docs/api.md`, `docs/security.md`, `docs/testing.md`, `docs/evaluation-matrix.md`, `docs/problem-traceability.md`.

## Known limitations
- Risk model is a transparent baseline (weights 30/30/20/20, saturating references), **not validated** against flood ground truth.
- Georeferencing supports **nadir camera, flat terrain** only; anything else is reported as *ungeoreferenced*. Video is only georeferenced with a supplied static camera. The ≤10 m target is **not claimed** for real flights.
- Building detection is not supported by COCO YOLO; use an aerial-trained model.
- Multi-temporal damage assessment from imagery is not implemented; damage severity is operator-entered or a labelled heuristic inference from flood extent.
- Facilities in the demo are simulated and unverified; the plan flags this.
- No real-time notification delivery, BigQuery GIS, or monitoring dashboards.
- Tamil text covers critical alert/SOS strings only and should be reviewed by a native speaker.

## Demo script
1. Sign in as OPERATOR. 2. *Disaster Prediction*: keep the simulated inputs, Calculate. 3. *Early Warning*: alert in English/தமிழ்.
4. *Satellite*: Analyse (shows SAMPLE label). 5. *Drone*: upload your own image (with camera fields if no EXIF), run detection; note ungeoreferenced handling.
6. *AI Agent Command Center*: Run analysis, read the timeline and warnings. 7. *Rescue Planning*: edit boats, add notes, Approve.
8. *Geospatial* and *Reports*: view map, export GeoJSON/CSV. 9. Sign in as VIEWER and confirm approve/SOS list are denied.
