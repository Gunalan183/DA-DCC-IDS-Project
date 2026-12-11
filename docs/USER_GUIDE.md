# User Guide

## What the system does

DA-DCC-IDS classifies IoT network flows into known attack classes and
detects *unknown* (open-set) attacks. Every prediction gets one of
three decisions:

- **LABEL** — confident known-class prediction (with attack name)
- **ABSTAIN** — known class but low calibrated confidence
- **REJECT** — fused OOD score above τ_open=0.588 → likely unseen attack

## Using the dashboard (http://localhost:5173)

| Page | Purpose |
|---|---|
| Dashboard | Totals, decision/attack distributions, timeline |
| Predict | Single-flow feature form → LABEL/ABSTAIN/REJECT |
| History | Paginated prediction log with filters |
| Dataset | Upload a TON_IoT-format CSV for batch scoring |
| Models | Active model metadata + metrics |

## Interpreting a prediction

- `confidence` — temperature-calibrated closed-set probability
- `ood_score` — fused 7-signal OOD score in [0,1] (higher = more OOD)
- `reason` — human-readable explanation of the decision
- Per-signal breakdown (msp, cmaha, energy, knn, rawmaha, classmaha,
  vim) is stored in `prediction_scores` for audit.

## Typical workflow

1. Upload a CSV via Dataset page (same schema as TON_IoT).
2. Batch scoring returns per-row decisions + counts.
3. Review REJECT rows in History — candidates for new attack classes.
4. Retrain periodically; register new model versions via
   `POST /api/models/versions`.
