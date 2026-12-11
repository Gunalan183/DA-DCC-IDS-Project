# Data Lineage

## Sources

| Artifact | Origin | Notes |
|---|---|---|
| `train_test_network.csv` (root) | User-supplied TON_IoT merge | 211,043 rows, 44 cols, BOM header |
| Per-device TON_IoT CSVs | **Pending from user** | Needed for true device-aware Gaussians |
| Paper PDF | User-supplied | `DA-DCC-IDS_..._Uncertainty.pdf` → `paper_text.txt` |

## Pipeline lineage

1. `src/data/merge_data.stamp_single_csv` → `data/interim/merged/ton_iot_merged.parquet`
   - adds `device='unknown_all'`, `source_file`
   - manifest: `ton_iot_merged.manifest.json`
2. `src/preprocessing/preprocessing_pipeline.run_pipeline` →
   `data/processed/research/{closed_set,open_set}/*.parquet`
   - labels via `src/preprocessing/labels.py`
   - burst-grouped split manifest: `split_manifest.json` (exact indices)
   - feature schemas: `models/research/{closed_set,open_set}_schema.json`
   - open-set selection ranking: `open_set_feature_ranking.json`
3. `scripts/train_research_models.py` → `models/research/*.pkl|json`,
   `reports/research_metrics.json`

## Split protocol (no leakage)

- Burst groups of 50 rows within (device, class); groups stratified into
  70/15/15. Verified: no group id appears in two partitions.
- Unknown classes split 50/50 tune/eval once; tune used ONLY for fusion
  weights + open-set temperature; eval reserved for final AUROC.
- All scalers/encoders/SVD/Gaussians/KNN fit on train-known only.
- Per-class thresholds τ_c fit on validation only.
