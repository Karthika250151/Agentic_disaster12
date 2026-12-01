# API (all `/api/*` require `Authorization: Bearer <token>`; interactive docs at `/docs` in dev)
| Endpoint | Role | Notes |
|---|---|---|
| GET /health | public | integration status |
| POST /api/prediction/analyze | ANALYST+ | 422 on invalid or <2 factors |
| GET /api/prediction/history | VIEWER+ | |
| POST /api/detection/upload | ANALYST+ | multipart; magic-byte + size checks; 400/413/415 |
| POST /api/detection/analyze | ANALYST+ | 503 if YOLO unavailable |
| GET /api/detection/results/{id}[/annotated] | VIEWER+ | |
| POST /api/satellite/analyze | ANALYST+ | live Earth Engine or labelled sample |
| GET /api/map/layers?event_id= | VIEWER+ | |
| POST /api/agents/analyze · GET /api/agents/status | ANALYST+ / VIEWER+ | |
| POST /api/rescue/plan · GET /api/rescue/plans · GET /api/rescue/decisions | ANALYST+ / VIEWER+ | |
| POST /api/rescue/approve · /reject | OPERATOR+ | 409 if already decided |
| GET /api/events | VIEWER+ | |
| POST /api/sos | any signed-in | returns receipt only |
| GET /api/sos · PATCH /api/sos/{id} | OPERATOR+ | search with `?q=` |
| POST /api/reports/export | VIEWER+ | `geojson` or `csv` |
Errors: FastAPI `detail` (string or validation list) or `{error:{code,message}}` for 500s.
