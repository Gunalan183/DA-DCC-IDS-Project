# Research Analysis — DA-DCC-IDS (IEEE Access, DOI 10.1109/ACCESS.2026.3732976)

Source: `DA-DCC-IDS_Trustworthy_Open-Set_IoT_Intrusion_Detection_Under_Temporal_and_Device_Uncertainty.pdf` (27 pages, extracted to `paper_text.txt`).

## 1. What the paper actually is

DA-DCC-IDS is **not a new learning algorithm** — it is an integrated
trustworthiness pipeline with two parallel tracks feeding a shared
three-way decision rule:

- **Closed-set track**: stacked ensemble (LightGBM + XGBoost + CatBoost
  softmax outputs → 18-dim meta-input → LogisticRegression meta-learner
  C=1.0/lbfgs/1000 iters) + per-class thresholds + temperature scaling
  (audit only).
- **Open-set track**: two-stage LightGBM/XGBoost backbone → 300 sampled
  leaf indices → one-hot leaf matrix (~16.1k cols) → TruncatedSVD d'=150
  (retained var 0.896) → **per-device Mahalanobis Gaussians (M=7 devices,
  ε=10⁻³)** → min-over-devices distance → **7-signal convex fusion**
  anchored by pointwise max with device-Mahalanobis → acceptance score.
- **Decision**: REJECT if s_acc < τ_open (0.588); else ABSTAIN if
  calibrated confidence C_stk < τ* (0.4623); else LABEL argmax class.

## 2. Paper-specified values (verified from text)

| Item | Paper value | Source |
|---|---|---|
| Devices | 7: fridge, garage door, motion light, weather station, GPS tracker, thermostat, Modbus | §III-A, Table 2 |
| Known classes | 6 (normal + 5 attacks per Table 3; exact list partially garbled in extraction) | Table 3 |
| Unknown families (TON_IoT) | XSS + scanning, 10,089 rows → 5,044 tune / 5,045 eval | §III-C1 |
| Splits | open-set backbone: stratified 70/15/15 (175,721/37,654/37,655); closed-set: burst-grouped (176,037/37,558/37,435), re-aligned | §III-C1, §V-A |
| Raw features | 35 per flow | §III-A |
| Engineered features | 166 (open-set pool → LightGBM-importance filter → **52**) ; 177 (closed-set, all retained) | §III-C3, §IV-A |
| Feature engineering | row mean/std/max/min/range/CV, top-variance z-scores, pairwise products of top-5 variance cols, row entropy; closed-set adds win5_*/win20_* rolling + seq_*_change10 burst counters, reset every 50 rows | §III-C3 |
| LightGBM (closed) | depth 8, leaves 90, lr 0.05, n 600, subsample/colsample 0.8, l1 0.01, l2 0.1, early stop 50 | §V-A |
| XGBoost (closed) | hist, depth 7, lr 0.05, n 500 (no early stop), min_child_weight 5 | §V-A |
| CatBoost (closed) | depth 8, lr 0.05, 800 iters early stop 50, l2_leaf_reg 3.0, Bernoulli 0.8, TotalF1 | §V-A |
| Sample weights | w_c ∝ 1/f_c with 3× boost on attack classes (all 3 boosters) | §V-A |
| Open-set backbone | two-stage LGBM+XGB ensemble; LGBM backbone ~2,100 trees; 300 trees sampled evenly for leaf embedding | §IV-A, §IV-C3 |
| SVD | d' = 150, retained variance 0.896, ε-reg 10⁻³ for Gaussians (swept 1e-7…1e-2) | §IV-C3/C4 |
| Device Gaussian | μ_d, Σ_d = Cov + εI per device on φ(x) ∈ R¹⁵⁰; score = min_d Mahalanobis | Eq. 5–7 |
| C_maha orientation | **increases with distance** (empirical; unknowns sit CLOSER to device manifolds: mean dmin 91.2 vs known 93.5) | §IV-C4 |
| Normalisation | range-norm [d_lo, d_hi] over pooled test+unknown rows for C_maha and 5 aux signals | Eq. 8, Table 6 note |
| 7 signals | C_prob (MSP), C_maha, Energy (logsumexp T=1), KNN k=50 L2-normalised leaf emb, Raw-Maha (per-device Mahalanobis on TruncatedSVD(50) of raw feats), Class-Maha (per-class on leaf-SVD), ViM residual (∥φ − PPᵀφ∥, PCA D=50) | §IV-C5 |
| Fusion | w_j = max(0, a_j−0.5)/Σ max(0,a_i−0.5), a_j = tuning AUROC; s_acc = max(wᵀs, C_maha) | Eq. 10–11 |
| Paper weights | MSP .140, DeviceMah .311, KNN .146, ViM .403; Energy/RawMah/ClassMah = 0 | Table 7 + prompt |
| Temperatures | T*_closed = 0.9937, T*_open = 2.0256 (NLL-minimised) | Eq. 12–13 |
| Thresholds | τ_open = 0.588 (max F1 on unknown over val+5,044 tune), τ* = 0.4623 (min selective risk λ=0.5, risk 0.0923) | §IV-C7/C8 |
| Per-class τ (closed) | backdoor .120, ddos .100, injection .200, normal .040, password .120, ransomware .180 | §V-B |
| Metrics | closed: acc/P/R/macroF1/wF1/OvR-AUROC; open: AUROC, AUROC20 (interp. TPR over FPR∈[0,0.2]), FPR@95, PR-AUC; ECE/MCE/Brier 15 bins; selective risk λ∈{0.1,0.5,1} | §V-A |
| Paper results | closed macroF1 0.8673; open AUROC 0.9608 (fusion), 0.9491 (device-Mah alone); ECE 0.0212→0.0215 | §V |
| Headline claim | temporal ablation: closed F1 0.867→0.330, open AUROC stays 0.961 | §V-I |

## 3. Engineering decisions required (not fully specified)

- Exact 166/177 feature **names** are not enumerated; we implement the
  described operations (row stats, z-scores, pairwise products, entropy,
  rolling win5/win20, seq change counters) and document count deltas.
- "Two-stage backbone (binary then multiclass)" exact architecture is
  ambiguous → implement LGBM multiclass backbone (matching the 2,100-tree
  leaf source) + XGB companion; document interpretation.
- Table 4's eleven preprocessing steps (P1–P11) partially lost in PDF
  text extraction → reconstructed: merge+device stamp, type encoding,
  constant-col removal, missingness indicators, zero imputation,
  device encoding, scaling, burst-grouped split, absolute-time removal,
  engineered features, train-only balancing.
- Burst definition: paper resets seq counters every 50 rows → adopt
  50-row burst groups for the grouped split.
- Per-class known list: paper Table 3 partially garbled; our dataset has
  7 known classes (incl. `dos`) vs paper's 6 → **deviation to document**.

## 4. Assumptions needing validation

- **Device identity**: requires per-device TON_IoT CSVs (filename →
  device). User will provide. Until then device column is a stub.
- Our CSV (`train_test_network.csv`, 211,043 rows, 44 cols) ≠ paper corpus
  (261,119 rows, 35 features, 7 device files) → numbers will differ;
  paper metrics are reference-only, never hardcoded.
- IoT-23/N-BaIoT not yet acquired (Phase V-K equivalent deferred).
- DL baselines (torch absent) deferred — document as limitation.

## 5. Features not described by the paper

- Web dashboard, REST API, SQLite history — engineering additions.
- Our simplified 3-signal OOD prototype (`backend/ml/ood_detector.py`)
  predates this analysis; the paper-faithful pipeline supersedes it.
