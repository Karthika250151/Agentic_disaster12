# Architecture
```
React (Vite, TS, Tailwind) ── /api ──> FastAPI (Cloud Run)
                                         ├─ api/routes.py      HTTP, validation, RBAC, persistence only
                                         ├─ domain/            prediction · geo · rescue · detection (pure, tested)
                                         ├─ agents/            orchestrator (asyncio) + narrator (Gemini | template)
                                         └─ services/          store (memory | Firestore) · satellite (Earth Engine | sample)
```
**Principle:** deterministic Python computes every number; Gemini only narrates supplied facts, with JSON output validated by Pydantic and cached by evidence hash.
**Agent topology:** `Prediction ‖ Vision → Damage → Geospatial → Priority → Rescue`; a failed agent halts dependants and the failure is returned.
**Human gate:** plans are created `PENDING_APPROVAL`; only OPERATOR/ADMIN can approve/reject; approval records a decision, it never dispatches.
**Data labels:** every event/prediction carries `real | simulated | sample | operator_entered`.
**Google ADK:** planned mapping is `ParallelAgent([Prediction, Vision])` then `SequentialAgent([...])`; not implemented here.
