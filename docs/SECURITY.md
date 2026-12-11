# Security Notes

## Current state (prototype)

- FastAPI CORS: `allow_origins=["*"]` — development only.
- No authentication/authorisation on any endpoint, including admin
  (`/api/models/versions`, `/api/audit`).
- SQLite file DB (`backend/data/app.db`) — single-user, local.
- Uploaded CSVs stored under `backend/data/uploads/` — validate size
  and schema before parsing in production.
- No secrets are committed; no external API keys used.

## Required before real deployment

1. Restrict CORS to the frontend origin; serve over HTTPS.
2. Add auth (the `users` table + password hashing exists; wire an
   auth middleware and role checks: viewer/operator/admin).
3. Rate-limit `/api/predict*` and `/api/dataset/upload`.
4. Input validation: cap rows/columns, reject non-CSV content,
   scan for formula injection before export.
5. Audit-log all mutating endpoints (helpers exist in `database.py`).
6. Run the API as a non-root user; keep SQLite on a private volume.

## Model-security considerations

- OOD scores are advisory; a REJECT does not block traffic by itself.
- Adversarial evasion of GBM leaf embeddings is possible; monitor
  `prediction_scores` drift via the audit/experiment tables.
