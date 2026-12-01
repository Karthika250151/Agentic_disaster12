# Problem traceability
| Requirement | Status | Source | Endpoint | Tests |
|---|---|---|---|---|
| Multi-source satellite + UAV | Partial: UAV yes; satellite = EE adapter (unverified) / sample | `services/satellite.py`, `domain/detection.py` | `/api/satellite/analyze`, `/api/detection/*` | test_detection |
| Multi-temporal analysis | Partial: before/after SAR windows only | `services/satellite.py` | `/api/satellite/analyze` | none |
| Detect people/vehicles | Yes (needs YOLO weights) | `domain/detection.py` | `/api/detection/analyze` | test_detection (stub detector) |
| Detect buildings | **No** (documented) | `UNSUPPORTED_CLASSES` | — | asserted in test_detection |
| Real-world location estimation | Yes, nadir/flat only | `domain/geo.py` | detection analyze | test_geo |
| Damage assessment | Partial: operator-entered or heuristic, labelled | `agents/orchestrator.py` | `/api/agents/analyze` | test_agents |
| Affected-area analysis | Partial: flood extent fraction per zone | `domain/rescue.py` | agents/plan | test_rescue |
| Geospatial integration, roads, facilities | Partial: facilities + blocked flag; no road network | `domain/rescue.py` | `/api/map/layers` | test_rescue |
| Agentic prioritisation + recommendations | Yes (asyncio, not ADK) | `agents/` | `/api/agents/analyze` | test_agents |
| Annotated video | Yes (needs weights) | `process_video` | analyze + `/annotated` | test_detection |
| GeoJSON / CSV export | Yes | `api/routes.py` | `/api/reports/export` | test_api (unrun) |
| Post-mission map | Yes | `MapView.tsx`, `Geo.tsx` | `/api/map/layers` | none |
| Georeferencing accuracy evaluation | Synthetic only | `scripts/evaluate_georef.py` | — | test_geo |
