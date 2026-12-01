# Six-parameter mapping (with evidence level)
| Parameter | Implemented | Evidence / gap |
|---|---|---|
| Code quality | domain/API separation, typed Python, strict TS, Ruff config | Ruff and `tsc` **not run** |
| Security | RBAC, Firebase verify, upload validation, CORS, rate limit, no secrets | API tests unrun; see gaps in security.md |
| Efficiency | frame sampling, threadpool for CV, Gemini cache, lazy routes/chunks, latency header | No benchmarks measured beyond georef script; detection `processing_ms` recorded per run |
| Testing | 34 executed domain cases + unrun API/UI/E2E suites | coverage unmeasured |
| Accessibility | semantic HTML, labels, skip link, focus ring, reduced motion, icon+text risk, table map alternative, EN/TA | no full axe/contrast audit run |
| Problem alignment | see problem-traceability.md | partial items flagged |
