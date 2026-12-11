# Limitations & Threats to Validity

1. **Device granularity**: the supplied CSV is a single merge with no
   device column; all rows are stamped `unknown_all`. Device-aware
   Mahalanobis/raw signals therefore use ONE Gaussian. Supplying the
   per-device TON_IoT files restores the paper's 7-device design —
   `src/data/merge_data.merge_device_csvs` is ready.

2. **Feature-count gap**: paper engineers ~177 closed / 166→52 open
   features from 35 raw fields. Our CSV exposes 40 usable fields →
   realised counts are 102 closed / 60→52 open. The 52-feature open-set
   target is met; absolute capacity is lower.

3. **Unknown-class mismatch**: paper holds out {xss, scanning}; ours
   holds out {xss, scanning, mitm} and keeps `dos` as known (7 classes
   vs 6).

4. **Energy signal degeneracy**: for GBM probabilities (sum=1),
   −logsumexp(log p)≈0 carries no signal; fusion weight ≈0 — same
   behaviour the paper reports (energy weight ~0 in Table 7).

5. **Threshold provenance**: τ_open=0.588 and τ*=0.4623 are the paper's
   TON_IoT values. On this dataset they are applied as published;
   `reports/research_metrics.json` shows realised operating points.
   Re-deriving them on our tune split is a documented TODO.

6. **Cross-dataset generalisation** (IoT-23, N-BaIoT) not evaluated —
   datasets not supplied.

7. **Prototype security**: CORS is permissive, no auth on admin
   endpoints, secrets are not used. See SECURITY.md before any
   non-local deployment.

8. **Temporal proxies**: CSV lacks timestamps; `tf_dt_*` features use
   row-delta proxies on `duration`/byte counters.
