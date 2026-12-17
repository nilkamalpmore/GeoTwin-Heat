# Experiment 6 — uncertainty components (revision analysis)

This folder holds the code, tests and outputs of Experiment 6, the analysis that separates the uncertainty components of the scenario-cooling and accuracy results in the revised GeoTwin-Heat manuscript. The method and results are described in **Supplementary Section S10 (Table S9)** and summarised in Section V-G and Table 10 of the paper; it is the step marked **E** in Algorithm 1.

Added in release **v1.2**. The files are as run on 16 December 2026; nothing here was changed afterwards.

## What it does

1. Checks the SHA-256 of the input dataset and protocol, then reproduces the reference scenario coolings and the 2025 MAE with the saved Stage 8 model bundle. It stops if any reproduction fails.
2. Reference-fit check: refits XGBoost once on all 2021–2024 records and compares it with the saved model; it stops before resampling if any target differs by more than 0.0015 °C.
3. Reports each component separately, never pooled:
   - (i) between-scene intervals with the fitted models held fixed;
   - (ii) 1,000 refits of XGBoost and linear regression on training scenes resampled with replacement (canonical row order; a refit interval is withheld if more than 1% of refits or refit pairs fail);
   - (ii-b) year-blocked resampling and leave-one-year-out (descriptive);
   - (iii) XGBoost − linear differences;
   - (iv) perturbation sizes 0.025–0.10.

Evaluation records, scenario bounds and treatment masks are fixed across refits. The design is in `EXP6_DESIGN_NOTE_v2.md`; the registered protocol it implements is `PROTOCOL_v1.6.md` (OSF, DOI 10.17605/OSF.IO/BPTYQ).

## Files

| Path | Content |
|---|---|
| `exp6_uncertainty_components.py` | Analysis script (SHA-256 `f66e2c06…`) |
| `tests/test_exp6.py` | 36 unit and integration checks on synthetic data, including the canonical-order and failure-rule tests |
| `PROTOCOL_v1.6.md` | Registered protocol (SHA-256 `b799e4d0…`; the script checks it) |
| `EXP6_DESIGN_NOTE_v2.md` | Design note for this experiment |
| `results/exp6_20261216_1131/` | All outputs of the reported run: per-draw files, summaries and `exp6_verification.json` (input hashes, software versions, reproduction checks) |
| `logs/exp6_20261216_1131.txt` | Console log of the reported run |

## How to run

From the repository root, with Git LFS files downloaded (`git lfs pull`) and Python 3.11 or newer with numpy, pandas, scikit-learn and xgboost:

```bash
cd revision_analyses/exp6_uncertainty_components
python tests/test_exp6.py            # expect: 36/36 checks passed
python exp6_uncertainty_components.py \
  --data ../../data/final/geotwin_stage7_modeling_dataset_2021_2025.csv \
  --bundle PATH/TO/geotwin_stage8_selected_model_bundle.joblib \
  --protocol PROTOCOL_v1.6.md \
  --out results/my_run
```

`--bundle` is the Stage 8 model bundle written by `code/python/stage8_train_models.py`. The reported run used a bundle with SHA-256 `b4b74b44260b99dfb6c3397dc84fd029494ff0ee22c9bcfff31322588643407e` (recorded in `exp6_verification.json`), produced by rerunning Stage 8 in a Linux environment with Python 3.12.3, numpy 2.5.5, pandas 3.1.1, scikit-learn 1.8.0 and xgboost 3.1.3. A bundle from a different environment may differ slightly; the script's reproduction checks show whether it reproduces the reference values. The run takes about 15–30 minutes, mostly for the 1,000 refits.

## Reported run

16 December 2026, 11:31–11:45 UTC. All 15 reproductions passed; the reference refit was identical to the saved model; 1,000 of 1,000 refits succeeded for both models, and no interval was withheld. Summaries reproduce from the per-draw files. The published Table 9 intervals used 2,000 between-scene resamples; component (i) here uses 20,000, and the two differ by at most 0.008 °C.
