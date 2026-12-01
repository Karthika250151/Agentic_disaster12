# Security
- **AuthN:** Firebase ID tokens verified server-side (`AUTH_MODE=firebase`); role from a server-set custom claim. `AUTH_MODE=dev` (local only) disables `/docs` exposure in other modes.
- **AuthZ:** per-endpoint `require(permission)`; SOS contents visible to OPERATOR+ only; reporters get a receipt.
- **Input:** Pydantic `extra=forbid` with ranges; uploads validated by extension + magic bytes + size, streamed, stored under random names.
- **Secrets:** env / Secret Manager only; `.env.example` has names only; no credentials in frontend (Maps/Firebase web keys must be referrer-restricted).
- **Transport/CORS:** explicit origins, limited methods/headers; `nosniff`; per-user rate limit (in-memory; use Cloud Armor/API Gateway quotas for multi-instance).
- **Logging:** method/path/status/latency only; no SOS text or contacts.
- **IAM:** dedicated service account with `datastore.user`, `secretmanager.secretAccessor`, `logging.logWriter`.
- **Gaps:** rate limiter is per-instance; no malware scanning of uploads; no audit-log export; dev tokens must never be deployed; Firestore security rules not included (backend is the only client).
