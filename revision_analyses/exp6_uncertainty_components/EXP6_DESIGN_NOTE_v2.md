# Experiment 6 — design note v2 (15 Dec 2026, 23:15 IST)

**Status:** revised after the co-author's review of v1 (15 Dec, 23:00). She supported the overall design subject to six clarifications; this version incorporates them. **No code has been written or run.** On confirmation, the choices are logged as implementation decisions in `DEVIATIONS_AND_DECISIONS_LOG.md`. No OSF action.

**Scope statement (for the manuscript and the R2.M9 response):** Experiment 6 provides a transparent set of uncertainty and sensitivity components. It does not quantify all uncertainty, and no component is pooled with another.

**Correction to v1 (D6).** v1 said a fresh seed-42 refit does not reproduce the saved Stage 8 model. That rested on a hint in the Experiment 8 code, not on evidence. In Experiments 9 and 10, a fresh refit with Table B1 settings reproduced the published 2025 MAE (XGBoost 2.6529, linear 2.3775). Whether a refit reproduces the saved model's *predictions* exactly has not been tested; step R2 below tests it.

---

## 1. Targets (D1, with clarification 1)

| Target | Records | Status |
|---|---|---|
| **T1 Scenario cooling** (Table 9 definition: scene-weighted mean of baseline − perturbed prediction), seven scenarios × XGBoost and linear | Reported **pooled 2024–2025** (the published Table 9 set) **and separately for 2024 and 2025** | **Conditional model-response variation on fixed evaluation records.** The 2024 records are part of the 2021–2024 training years, so neither the pooled nor the 2024 values describe future predictive uncertainty. The 2025 values are on held-out records, but the target is still a model response, not an observed cooling. |
| **T2 Accuracy** — 2025 pixel MAE and scene-macro MAE, XGBoost and linear, fitted 2021–2024 | 2025 test records | Temporally held out. |

## 2. Reproduction and reference-fit check (D2, with clarification 3) — before any component

- **R1.** With the saved Stage 8 XGBoost (`--bundle`) and the linear refit: reproduce the 12 uniform Table 9 coolings and the XGBoost hotspot cooling (±0.0015), and Table 7 2025 MAE (linear 2.377, XGBoost 2.653). Stop on failure.
- **R2 (reference-fit check, new).** Refit XGBoost once on the **full** 2021–2024 data (no bootstrap) with Table B1 settings and seed 42, in the run's environment. Compare it with the saved model: maximum and mean absolute prediction difference on the 2024–2025 records, and the difference in each T1 cooling and T2 MAE. Report it as a **separate line**, never mixed with sampling variability. If the predictions differ, the bootstrap spread is centred on refits, and the report shows the saved-model value, the full-data refit value and their difference side by side. The environment (package versions, OS) is recorded.

## 3. Components

**(i) Between-scene variation (D3, with clarification 4).** Scenes are sampled **uniformly** with replacement, as many as in the original set; 20,000 resamples, seed 42; 2.5th/97.5th percentiles; approximate (scenes are not independent).
- T1 cooling: the statistic is the **ratio of weighted sums** over the drawn scenes, Σ(w·Δ) / Σ(w), where each drawn scene contributes its records' weighted cooling sum and weight sum (a scene drawn k times contributes k times). This is the published Stage 9 definition.
- T2 pixel MAE: Σ|e| / N over the drawn scenes' records (each drawn scene contributes its absolute-error sum and record count, k times if drawn k times).
- T2 scene-macro MAE: the mean of the drawn scenes' per-scene MAE (equal weight per drawn scene).

**(ii) Model-fit variation (D4–D6, with clarifications 2–4).**
- **Unit and set:** the 25 training scenes of 2021–2024; 1,000 draws of 25 scenes with replacement, uniformly; seed 42. **The same 1,000 draws are used for XGBoost and linear regression.**
- **Duplication:** each drawn scene's records are **physically duplicated** (k copies if drawn k times), each copy keeping its **original** `scene_balanced_weight`. Weights are not multiplied or rescaled. (Duplicating rows and multiplying weights need not give the same XGBoost fit, because of row subsampling and the histogram method.)
- **Fits:** Table B1 XGBoost (seed 42 for every draw) and weighted linear regression, primary panel.
- **Held fixed:** the evaluation records, the NDVI/NDBI 5th–95th percentile bounds (from the full 2021–2024 data) and the hotspot mask (from the saved model's baseline). Only the fitted model varies. This defines a conditional target.
- **Failures:** every draw is recorded with a status. Linear: the weighted design matrix (with intercept) is checked for full column rank; a rank-deficient draw is flagged. XGBoost: any exception is caught and recorded. **No draw is silently discarded.** Summaries are computed over all draws with status "ok", and the number of flagged or failed draws is reported beside every interval. If more than 1% of draws fail for a model, its interval is withheld and only the counts are reported.
- **Interval:** 2.5th/97.5th percentiles of the 1,000 values; also the mean and SD.
- **Monte Carlo SE of each endpoint:** the SD of that percentile over 2,000 bootstrap resamples of the 1,000 values (seed 43). Labelled **numerical uncertainty from finite resampling, not scientific uncertainty**.

**(ii-b) Year-blocked sensitivity (D7, with clarification 5).** Years 2021–2024 sampled **independently with replacement** (four draws per resample), 1,000 resamples, seed 42, which preserves the multinomial probabilities of the at most 35 distinct year combinations. Fits for repeated combinations are cached (identical inputs give identical fits). The number of distinct combinations drawn and the frequency of each are reported. Records are duplicated as in (ii). Labelled a **limited sensitivity check** (four years); no interval is interpreted.
- **Leave-one-year-out (additional, descriptive):** four refits, each omitting one of 2021–2024; values reported individually, not as an interval.

**(iii) Model-family difference (D8).** XGBoost − linear for each T1 cooling and T2 MAE: the point value; a **paired** scene bootstrap (the same scene draws for both models, as in (i)); and its spread across the 1,000 paired refits of (ii).

**(iv) Perturbation magnitude (D9).** Requested changes 0.025, 0.05, 0.075, 0.10 for greening (+NDVI), NDBI reduction (−NDBI) and combined (both), uniform treatment, both models, using the saved XGBoost and the linear fit; T1 cooling pooled and by year, with the (i) interval; mean realised change and the share of records limited by the bounds. Labelled model-response levels, not calibrated interventions.

**(v) Matching rules (D10).** No new computation. Experiment 3 (Table 14) shows matching-rule sensitivity **of accuracy only**; its effect on scenario cooling was not computed and is stated as **not quantified**.

## 4. Not quantified (D11, with clarification 6)
Stated explicitly in the manuscript and the response:
- LST retrieval error;
- intervention realisability (scenarios are spectral sensitivity tests);
- **hyperparameter tuning and model selection**: the hyperparameters and the two model families are fixed, so tuning and selection uncertainty are not quantified;
- matching-rule effects on cooling (Experiment 3 covers accuracy only);
- spatial support: Experiment 9 is a sensitivity analysis of accuracy at larger supports, not a cooling-uncertainty component;
- temporal dependence among scenes (all intervals approximate).

## 5. Tests (before any real run)
Synthetic data; independent recomputation of each component; mutation checks (e.g. weights multiplied instead of rows duplicated must be detected as different from the duplication path on a fixture where they differ; different draws for the two models must fail the pairing check; a silently dropped failed draw must fail the count check); year resampling frequencies compared with multinomial probabilities; integration test on the reference-file format.

## 6. Outputs
`exp6_verification.json` (reproduction, reference-fit check, environment, draw status counts); one CSV per component; per-draw values for (ii) and (ii-b) so every interval can be recomputed. Nothing combined.

**Requested:** the co-author's confirmation of this v2 (or amendments) before implementation.
