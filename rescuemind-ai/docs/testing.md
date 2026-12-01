# Testing
Commands: `cd backend && pytest --cov=app` · `cd frontend && npm test` · `npm run e2e` (backend + frontend running).

## Actually executed (sandbox, stand-in runner because pytest was unavailable)
`passed=34 failed=0` across `test_prediction`, `test_geo`, `test_rescue`, `test_detection` (real OpenCV with a stub detector), `test_agents`.
Coverage was **not measured**; no coverage percentage is claimed.

## Written but not executed
`backend/tests/test_api.py` (auth 401/403, validation 422, upload rejection, approval workflow incl. 409, SOS privacy, exports),
`frontend/tests/app.test.tsx` (login, 11-page navigation, error display, axe on login), `frontend/tests/e2e/workflow.spec.ts`.
Not covered: Firestore/Storage integration, real YOLO weights, Gemini, Earth Engine, Maps, full-page axe scans, contrast checks.
