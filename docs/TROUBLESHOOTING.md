# Troubleshooting

## Pipeline

**`FileNotFoundError: No CSV files found`** — point `merge_device_csvs`
at the directory containing the per-device TON_IoT CSVs, or run
`stamp_single_csv` for the merged fallback.

**Split manifest mismatch on re-run** — `data/interim/merged/
ton_iot_merged.parquet` row order must be stable; regenerate it from
the same source CSV. `split_manifest.json` pins exact indices.

**LightGBM `pandas dtypes must be int, float or bool`** — object/string
columns reached a booster; ensure categoricals pass through
`FeatureScaler` (ordinal encoding) before `fit`.

**Memory pressure during feature build** — temporal features loop over
burst blocks; reduce `DEFAULT_ROLL_FEATURES` in
`src/features/temporal_features.py` or process per-device.

## Backend

**`model_loaded: false` on /api/health** — run
`scripts/run_preprocessing.py` + training first, or check
`backend/models/` artefacts exist.

**CORS errors in browser** — dev server must run on :5173 (proxy) or
add the origin in `main.py` CORSMiddleware.

**SQLite `database is locked`** — single-writer DB; avoid concurrent
bulk inserts, or move to PostgreSQL per the original plan.

## Frontend

**Blank page / proxy errors** — ensure backend is on :8000; Vite proxy
is configured in `frontend/vite.config.ts`.

**Build fails on TS strictness** — run `npm run build` in `frontend/`;
fix surfaced type errors rather than disabling `strict`.
