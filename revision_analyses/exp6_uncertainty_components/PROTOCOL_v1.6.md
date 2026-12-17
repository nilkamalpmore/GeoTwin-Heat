# Pre-specified Analysis Protocol — GeoTwin-Heat Resubmission

**Manuscript:** IEEE Access, MS #Access-2026-53838
**Protocol version:** 1.6 · **Drafted:** 30 November 2026 · **Finalised:** 5 December 2026
**Supersedes:** v1.5, registered on OSF on 29 November 2026 (DOI 10.17605/OSF.IO/JXZTN). v1.6 differs from v1.5 only in Experiment 4 (Part A: the common-support rule, partial-dependence support statement and coefficient reporting rule), in Experiment 3 (Part B: two amended comparisons, with the registered comparison kept) and in the two Section 7 entries recording these changes. Everything else is unchanged.
**Status:** Final. Parts A and B approved in writing by all seven authors on 5 December 2026, after co-author review of the design, wording and implementation. To be registered on OSF; binding from the registration timestamp (Section 0). Experiments 3 and 4 are not to be run on real data before that registration.

---

## 0. Purpose, registration and limits

This protocol fixes the comparisons, metrics, decision rules and reporting commitments of the revision analyses before their outcomes are seen.

**Registration.** This file is registered unchanged, with an independent timestamp, before any experiment runs on real data: preferably an embargoed OSF registration released with the resubmission, otherwise a timestamped public commit or Zenodo deposit. The registration details (URL or DOI, date, SHA-256 of this file) are recorded in a **separate** file, `REGISTRATION_MANIFEST.md`. This file contains no hash of itself, since writing one in would change it.

**Limits.** Registration shows what was fixed and when. It does not make earlier analyses prospective. The climatology-plus-residual hybrids were specified after the 2025 results were seen and stay labelled retrospective. Only Experiment 11 can evaluate them on uninspected data.

**Rules.**
1. **Register, then run.** No experiment runs on real data before registration.
2. **Amend openly.** Changes get a dated entry in Section 7, before the affected experiment runs where possible. Amendments made after seeing results are labelled as such in the manuscript.
3. **Report regardless of direction.** Every pre-specified output is reported, including unfavourable ones.
4. **No selection on inspected data.** No model, feature, convention, hyperparameter, threshold or study area is chosen because of its performance on 2025 or on any new outcome.

---

## 1. Fixed reference state

| Item | Fixed value |
|---|---|
| Dataset | Stage 7 modelling dataset `geotwin_stage7_modeling_dataset_2021_2025.csv` as deposited with the paper, SHA-256 `f5c5fab5b333bcd1dc11bd944ea1d58c1a9ff1491d59eef106756eadb6f73ff7`. This is the SHA-256 in the repository's Git LFS pointer. Scripts refuse any other file in production runs. |
| Dataset identity | 105,251 records; 3,435 cells; 88 blocks; 33 scenes; splits train 47,627 / validation 31,518 / test 26,106 records and 15 / 10 / 8 scenes; no duplicate (cell, scene) pairs |
| Splits | `train` = 2021–2023; `validation` = 2024; `test` = 2025 |
| Primary panel | NDVI, NDBI, era5_overpass_air_temp_c, era5_overpass_rh_pct, era5_overpass_wind_m_s, era5_overpass_solar_w_m2, era5_48h_precip_mm, day_of_year |
| Extended panel | Primary + NDWI, dewpoint, 24 h temperature mean/max, 24 h RH, 24 h wind, 6 h solar |
| Target | `LST_C` |
| Fitting weights | `scene_balanced_weight` |
| Spatial folds | `spatial_cv_fold` (5 folds, Stage 7 assignment) |
| Seed | 42 unless a seed range is stated |
| Software | Python 3.12, scikit-learn 1.8.0, XGBoost 3.1.3 (Table B1) |
| Scenario bounds | 2021–2024 5th–95th percentiles: NDVI 0.0431–0.6382; NDBI −0.2448–0.1659 |
| Scenario clamp | Direction-safe: increase = min(a, max(U−x, 0)); decrease = min(\|a\|, max(x−L, 0)) |

---

## 2. Rules for every experiment

**Run validation (before any computation).** Each script checks:
- the input matches the dataset identity in Section 1;
- no (cell, scene) pair is duplicated;
- every predictor, target and weight is finite, and every weight is positive;
- years and splits agree: `train` contains only 2021–2023, `validation` only 2024 and `test` only 2025, and each scene belongs to exactly one year and one split.

Production runs also check that the data file's SHA-256 equals the reference value in Section 1. A failed check stops the run. Data other than the reference dataset (for example synthetic test data) can be used only with an explicit override flag, which is recorded in the run's output.

**Production-run safeguards.** A run on the reference data must name the protocol file (`--protocol`), and that file must declare this protocol version. Without it the run stops. The output directory must be new or empty. Reusing a directory requires an explicit `--overwrite`, which first deletes that script's own earlier outputs. This prevents results from an earlier run remaining beside the verification report of a run that failed.

**Run provenance.** Each run records the SHA-256 of the dataset, the script, any model bundle and this protocol file, plus library versions, in its verification output.

**Reproduction first.** Each experiment first reproduces the published numbers it touches, to within the stated tolerance. Reproduction is computed and checked *before* any new comparison is computed, written or displayed. If reproduction fails, the run stops and writes only the verification report.

**Scenes as clusters.** Cells within a scene share meteorology and acquisition conditions, so scenes are the clusters for evaluation and resampling. Scenes are *not* assumed independent of each other: scenes in the same season are temporally dependent, and the effective sample is smaller than the scene count. Cluster-bootstrap intervals are reported as approximate.

**Bootstrap definition.** Unless stated otherwise: 20,000 resamples, seed 42, 2.5th/97.5th percentiles. Each resample draws scenes with replacement, as many as in the original set. A scene drawn several times contributes several times. The statistic is recomputed from the drawn scenes' per-scene values: scene-macro quantities give each drawn scene equal weight; scene-weighted quantities (as in the published Stage 9 scenario intervals) weight each drawn scene by its total `scene_balanced_weight`. Each experiment states which applies.

**Metrics.** Pixel MAE, RMSE and R²; scene-macro MAE and RMSE; mean bias. Every result states its records, cells and scenes.

**Coverage reporting.** Wherever a rule removes data, report together: (i) metrics on the retained subset; (ii) metrics on the subset common to all compared rules; (iii) the coverage loss — scenes, records and cells retained, as counts and percentages. Accuracy conclusions come from (ii); operational conclusions must also weigh (iii).

**Language.** Experiments *address* reviewer comments; whether a comment is resolved depends on execution, interpretation and the response, and finally on the reviewers. Feature-group comparisons describe predictive dependence, not causes. Changes in distributions are reported as shift. Differences in fitted relationships are reported descriptively, as relationship-stability diagnostics (Experiment 4). The manuscript does not claim a relationship change, drift or concept drift. Predictor values from after the Landsat overpass (check 6.1) are described as *information from after the overpass*. Each result states which task it addresses: retrospective estimation of a past scene, where later imagery can be legitimate, or prediction using only information available at the overpass, where it is not. Such information is called leakage only with that qualification.

**Pre-registration checks.** Checks 6.1–6.4 in Section 6 are completed and logged before registration. Check 6.5 is completed before the 2026 extraction.

---

## 3. Experiments on existing data

### Experiment 8 — Scenario denominator audit
**Addresses:** R2 Minor 4. **Data:** Stage 7 CSV + saved Stage 8 bundle. **Script:** `exp8_scenario_denominator_audit.py`.

For every scenario, pooled and by period (2024 refit period; 2025 held out), report: total records, unique cells and scenes; treated records, unique treated cells and treated scenes; treated fraction (unweighted and scene-weighted); counts of treated records whose requested change was fully, partly or not realised because of the direction-safe bound; and realised mean NDVI/NDBI change, **both scene-weighted and unweighted**, over all records and over treated records. For the hotspot scenario, also report cells treated in every scene they appear in, in some scenes only, and never.

**Reproduction (Stage 9 definitions):** hotspot treated fraction, unweighted, 20.011% (±0.005 percentage points); combined-moderate realised change, **scene-weighted**, +0.0469 NDVI and −0.0468 NDBI (±0.00015).
**Use:** expanded Table 9 or a supplementary table. No modelling decision depends on it.

### Experiment 1 — Fair climatology–hybrid comparison
**Addresses:** R1.5; supports R1.4 and R2 Minor 1. **Data:** Stage 7 CSV. **Script:** `exp1_climatology_hybrid_comparison.py`.

**Design.** 2 × 3: historical cell mean ∈ {scene-weighted, unweighted} × model ∈ {climatology, climatology + linear residual, climatology + XGBoost residual}. Fixed for all six cells: primary panel; scene-balanced weights in the residual fit; fitting periods (2021–2023 → 2024; 2021–2024 → 2025); seed 42; Table B1 hyperparameters.

**Consistent centring.** Within each convention one mean definition is used throughout. The standalone climatology predicts with the full-history cell mean; the hybrid uses that same mean as its baseline at prediction time, and leave-one-observation-out means of the same convention to centre the training targets.

**History policy.** Every training cell must have at least two observations in the fitting period (so a leave-one-out mean exists), and every evaluation cell at least one. If either fails, the run stops and reports the counts. No fallback is used in this experiment. This matches the singleton handling in the recovered hybrid code, as confirmed by author review on 29 November 2026. *(Any later experiment that needs one uses a pre-specified leave-one-out global mean that excludes the current target, declared in that experiment.)*

**Primary convention:** scene-weighted, chosen in advance to match the scene-balanced objective used everywhere else. **Pre-specified sensitivity:** unweighted.

**Reproduction (computed before the new cells):** weighted climatology 2.695 / 1.449; unweighted + linear 1.702 / 1.275; unweighted + XGBoost 1.715 / 2.000 (pixel MAE, 2024 / 2025; ±0.0015).

**Contrasts** (scene-cluster bootstrap of scene-macro MAE, equal weight per drawn scene): convention effect (unweighted − weighted, within each model); residual effect (hybrid − climatology, within each convention). Metrics include unique cell counts.

**Preserving the historical result.** The originally reported 1.275 °C (unweighted, retrospective) stays in the manuscript beside the harmonised scene-weighted result. Both are labelled, and any difference is stated and explained.

### Experiment 2 — Weather and predictor-group ablation
**Addresses:** R2 Major 2 and 5. **Data:** Stage 7 CSV; the original ERA5 extraction code (documentation only).

(a) **Integration audit.** Check 6.1 established from the original code that each ERA5-Land variable is reduced to one regional mean over the 5 km buffer (scale 11,132 m) per scene. All 3,435 cells therefore share every weather value within a scene. The audit confirms this in the Stage 7 data (exactly one distinct value per variable per scene) and reports any exception. It also reports how many ERA5-Land grid cells intersect the buffer. Interpretation: a model using weather alone cannot vary between cells within a scene. In a combined nonlinear model, weather can still change within-scene contrasts through interactions with NDVI and NDBI. The within-scene evaluation in (c) measures the combined effect.

(b) **Ablation.** Fit linear regression and XGBoost Primary on three panels — weather + day of year; spectral only (NDVI, NDBI); combined (published primary) — with identical splits, folds, weights and hyperparameters. Report spatial-CV out-of-fold, 2024 and 2025 results.

(c) **Within- and between-scene evaluation.** For every model and panel: *between-scene* error of scene-mean predictions against scene-mean observations; *within-scene* MAE and R² after subtracting each scene's observed and predicted means.

**Rule.** Statements about which inputs carry spatial information rest on within-scene metrics only. For the weather + day-of-year panel, within-scene skill is zero by construction in the 2024 and 2025 evaluations, where one fitted model predicts every record. In spatial cross-validation it can differ from zero only because different fold models predict records of the same scene; this is reported as such and not as spatial skill.

### Experiment 4 — Distribution shift and relationship stability
**Addresses:** R2 Major 5; R3.6. **Data:** Stage 7 CSV and predictions.

**Shift.** For every primary predictor and LST, compare training, 2024 and 2025 distributions (quantiles; standardised mean difference). Report per-scene error and bias for 2024 and 2025, and errors binned by predictor range, including whether 2025 errors concentrate outside the training range.

**Relationship-stability diagnostics (descriptive only).** Experiment 4 makes no formal test and no declaration that a relationship has changed. It describes how fitted relationships differ between periods, alongside the shift results above.

All three diagnostics use the same records and the same three periods: 2021–2023, 2024 and 2025.

**Common marginal spectral support (v1.6).** A record is retained if NDVI and NDBI each lie within the intersection of their 5th–95th percentile ranges in the three periods. The six scene-level predictors (the five ERA5-Land variables and day of year) are not used to remove records. This restriction gives common *marginal* support for the two spectral indices only. It does not establish common support for the scene-level predictors, or for joint combinations of any predictors. For each scene-level predictor, each period's minimum and maximum scene value, its record-weighted 5th and 95th percentiles, and the overlap of the three ranges are reported. The number of records, cells and scenes retained in each period is reported.

**Percentile convention.** All percentiles in Experiment 4 are computed over records. For scene-level predictors this weights each scene by its number of records; they are not equally weighted scene percentiles.

(a) *Period-specific linear fits.* Fit the weighted linear model on the primary panel separately in each period. Predictors are standardised by their 2021–2023 mean and SD, so coefficients are comparable across periods. Report the three sets of coefficients side by side. Each gets a 95% scene-cluster bootstrap interval, with 2,000 resamples drawn from that period's own scenes, so every period is present in every resample. These intervals are labelled descriptive and approximate. They are not adjusted for multiplicity, because no inference is drawn from them.

*Estimability and between-scene information (v1.6).* Estimability is checked for each coefficient against the full fitted design (X′WX including NDVI and NDBI): a coefficient is estimable if its unit vector lies in the row space of X′WX. A rank-deficient design does not make every coefficient non-estimable. The *between-scene information diagnostic* is the number of scenes minus the rank of the scene-level design (intercept plus the six scene-level predictors, one row per scene). It describes the between-scene information available to the scene-level coefficients. It is not the residual degrees of freedom of the record-level regression. With a full-rank scene-level design it is 8, 3 and 1 for 2021–2023, 2024 and 2025; rank deficiency can raise the diagnostic without improving identification. The number of the 2,000 resamples in which each coefficient was estimable is reported.

*Reporting rule (v1.6).*
- A coefficient that is not estimable in the full design is reported as "not estimable", with no value.
- Its interval is withheld if it is estimable in fewer than 1,900 of the 2,000 resamples.
- For scene-level terms and the intercept, the interval is also withheld if the between-scene information diagnostic is below 3.
- Scene-level coefficients and the intercept are reported in a supplementary table only and are never interpreted in the text, in any period.
- NDVI and NDBI coefficients may be described in the text, with sizes and intervals, when estimable and when their interval is not withheld.
- These thresholds are reporting safeguards, not guarantees of reliable uncertainty estimates.

(b) *Period-specific XGBoost partial dependence.* Fit XGBoost Primary (Table B1 settings, seed 42) separately in each period. For each primary predictor, compute a one-dimensional partial-dependence curve on 21 evenly spaced points across the intersection of its three periods' 5th–95th percentile ranges. If that intersection is empty, no curve is computed for the predictor, and this is reported. Each point is averaged over one fixed sample of 2,000 retained records drawn from all three periods (seed 42), so the three curves are evaluated on identical inputs. Joint support of these evaluations is not quantified: the shared sample can combine weather and spectral values that do not occur together in a given period, so the curves are descriptive, may involve extrapolation, and are not described as support-matched. Report the curves overlaid. For each predictor and each period pair (2024 vs 2021–2023; 2025 vs 2021–2023), also report the curve's end-to-end change, prediction at the upper grid point minus prediction at the lower grid point. This is a summary of the curve's direction and size, not a test statistic. The period-specific fits are diagnostics only. They are never used for prediction, evaluation or any modelling choice, and the 2025 fit adds no evaluation of 2025.

(c) *Context.* Report each period's predictor correlation matrix and variance inflation factors. These are context for reading (a) and (b). They do not establish that a difference is, or is not, explained by collinearity, and the manuscript does not use them that way.

**Reporting rule.** Differences are described with their sizes, for example "the NDBI coefficient is *a* °C per SD in 2021–2023 and *b* °C per SD in 2025", with the intervals from (a). They are never summarised as "relationship change", "drift" or "concept drift". Wherever a difference is described, the manuscript also names the possible explanations together:
- a genuine change in the predictor–LST relationship;
- model misspecification;
- correlated predictors exchanging weight;
- differences in sampling between periods (number of scenes, dates, cloud screening).

The manuscript also says these diagnostics cannot tell these explanations apart. With 8–15 scenes per period, small differences cannot be distinguished from noise, and the absence of a visible difference is not reported as evidence of stability.

**For the response letter:** the reviewer's "0.617 → 0.235" compares two models. Like-for-like: Primary 0.598 → 0.235; Extended 0.617 → 0.298.

### Experiment 5 — Scenario interaction and feature-space support
**Addresses:** R2 Major 8; supports R3.6. **Data:** saved models + Stage 7 CSV.

**Interaction contrast.** For XGBoost and linear regression, on identical records: combined cooling − greening cooling − reflective-proxy cooling, at moderate and strong levels. Report the scene-weighted mean (the Stage 9 definition), its scene-cluster interval (scene-weighted, 20,000 resamples), and its distribution by scene and year. The published table implies about −0.127 °C and −0.464 °C (sub-additive); the experiment tests that, it does not assume it. The interaction is called positive only if the contrast and its whole interval are above zero.

**Partial dependence.** XGBoost NDVI × NDBI surface on a 41 × 41 grid spanning the scenario bounds (NDVI 0.0431–0.6382; NDBI −0.2448–0.1659). Other features take their observed values over a fixed random sample of 5,000 evaluation (2024–2025) records, seed 42; each grid point is the mean prediction over that sample.

**Support.** Reference population: 2021–2024 records' (NDVI, NDBI). Each index standardised by its reference mean and SD. Gaussian KDE (`scipy.stats.gaussian_kde`, Scott's rule bandwidth) fitted to a random subsample of 20,000 reference records, seed 42. Low-support threshold: the 1st percentile of KDE density evaluated at that subsample. Report the fraction of perturbed evaluation records below the threshold, per scenario, and overlay the density contours on the surface.

### Experiment 7 — Compact neural-network baseline
**Addresses:** R3.2. **Data:** Stage 7 CSV.

`MLPRegressor` (scikit-learn 1.8.0) on the primary panel, fitted with `scene_balanced_weight` as `sample_weight` (supported in 1.8.0). Standardisation statistics computed from each fit's own training data (per CV fold during tuning). `early_stopping=False`, because built-in early stopping holds out a random internal split, which would break the spatial-block design; training length is instead a tuned hyperparameter, with `n_iter_no_change` set equal to `max_iter` so `max_iter` alone controls it. Other settings: `solver="adam"`, `learning_rate_init=1e-3`, default batch size.

**Search:** hidden layers {(32), (64), (64, 32)} × alpha {1e-4, 1e-3} × max_iter {100, 200, 400} = 18 configurations, selected by spatial-CV scene-macro MAE on 2021–2023 only. The selected configuration is refitted with seeds 42–46 and reported as mean ± SD with training time.

**Claims:** the Table B1 settings were fixed values whose full tuning history is not documented, so the manuscript will **not** claim equal tuning effort. It reports each model's search as it was. The MLP's 2025 result is secondary (2025 was inspected before it was added); its clean test is Experiment 11. The manuscript explains why image-based architectures need raster-patch inputs and a different design.

---

## 4. Experiments needing new Earth Engine extraction

### Experiment 3 — Temporal matching and leakage sensitivity
**Addresses:** R2 Major 4; R3.1. **Data:** export of `system:time_start` for each accepted Landsat scene and each Sentinel-2 mosaic member.

**Known before extraction (check 6.1):**
- by calendar date, the Sentinel-2 date is after the Landsat date in 13 of the 33 pairs, the same day in 5 and earlier in 15;
- the stored `time_difference_days` is measured from midnight UTC of the Sentinel date, so it is **not** used for any rule here;
- the four overpass weather predictors average ERA5-Land hourly images in [t − 1 h, t + 2 h), where t is the Landsat time.

**Definitions.** Δt is computed from actual acquisition times: the Landsat `system:time_start`, and the `system:time_start` of every Sentinel-2 granule in the matched daily mosaic. For a mosaic, |Δt| is the largest gap over its member granules. "Past-only" means every member granule was acquired at or before the Landsat time.

Tabulate the actual Δt for all 33 pairs, and for each pair state whether any predictor uses information from after the overpass. Re-run linear regression and XGBoost Primary under four matching rules: original; |Δt| ≤ 2 days; |Δt| ≤ 1 day; past-only. In addition, under the original matching, re-run with the overpass weather window replaced by [t − 3 h, t), which ends at the overpass. That is a weather-timing sensitivity, reported beside the matching rules, not as a replacement. Each result is labelled by task (Section 2, Language). Report per the coverage rule (Section 2). A change on retained subsets that disappears on the common subset is attributed to sample composition. Coverage loss is reported as an operational cost of stricter matching.

**Known before the v1.6 amendments (from the Experiment 3 acquisition-time metadata, extraction SHA-256 `fba730ae…`, 30 Nov 2026; no outcome computed).** All 5 same-date pairs have both Sentinel-2 granules acquired 19.8–20.3 minutes after Landsat, so 18 of 33 pairs use spectral information from after the overpass. Scenes retained (2021–2023 / 2024 / 2025): original 15 / 10 / 8; |Δt| ≤ 2 days 10 / 7 / 6; |Δt| ≤ 1 day 5 / 4 / 2; past-only 8 / 4 / 3; under all four rules 4 / 2 / 0.

**Amended rules (v1.6).** These rules were fixed after the acquisition-time metadata were known and before any outcome-based Experiment 3 computation. Their results are labelled "amended v1.6" wherever they are reported, and are never presented as registered in v1.5.

*(A1) Pairwise comparison with the original rule.* For each stricter rule (|Δt| ≤ 2 days, |Δt| ≤ 1 day, past-only), the original-rule model and the stricter rule's model are both evaluated on the stricter rule's retained evaluation scenes. The coverage of each comparison is reported.

*(A2) Combined configuration.* Past-only matching together with the [t − 3 h, t) overpass weather window. Its model and the original-rule model are evaluated on the past-only retained evaluation scenes. This is the only configuration in which no predictor is observed after the overpass. It is labelled “retrospective estimation restricted to predictor observation times at or before the Landsat overpass; operational product availability and latency are not evaluated”. Observation times at or before the overpass do not establish that the processed Landsat, Sentinel-2 or ERA5-Land products would have been available operationally at that time, so it is not described as prediction at the overpass. The lagged 24 h, 48 h and 6 h weather summaries already end at the overpass.

*Registered comparison kept.* The v1.5 comparison on the scenes retained under all four rules is computed and reported unchanged. Where it contains no scenes, it is reported as a coverage limitation of the registered comparison, not as evidence about model performance. Amended results are reported beside it and do not replace it.

*Limits.* With 2–6 evaluation scenes per comparison in 2025 (past-only: 3), results are descriptive. No interval is reported for fewer than 5 evaluation scenes, and per-scene errors are reported in every case.

### Experiment 6 — Uncertainty components, reported separately
**Addresses:** R2 Major 9; supports R1.6, R3.6. **Data:** outputs of Experiments 1, 3 and 5.

Components, never pooled into one interval: (i) between-scene variation (existing scene-weighted bootstrap); (ii) model-fit variation — XGBoost and linear models refitted on **1,000** scene-cluster resamples of the training years, with the Monte Carlo standard error of each reported interval endpoint; plus a year-blocked resampling, reported as a limited sensitivity check because only three or four years are available; (iii) model-family difference; (iv) perturbation-magnitude sensitivity at requested changes of 0.025, 0.05, 0.075 and 0.10, which are model-response levels, not calibrated interventions; (v) matching-rule sensitivity (Experiment 3). LST retrieval error and intervention realisability are stated as unquantified.

### Experiment 9 — Thermal spatial-support sensitivity
**Addresses:** R2 Major 3; supports Major 2 and 9. **Data:** new extraction (the sparse 150 m CSV cannot be used).

**What it is:** a test of how results change when inputs are averaged over larger footprints. It does not recover native ~100 m thermal measurements, and the manuscript will not say it does.

- **Reference grid:** the 30 m grid the original sampling used. Check 6.1 confirmed it as EPSG:32643 at 30 m with zero translation (pixel edges at multiples of 30 m). All 3,435 lattice points lie at x, y ≡ 75 (mod 150), and each point's snapped sample centre equals its own coordinates, so every point is the centre of one grid cell.
- **Relation to the native grid (check 6.2):** all 33 scenes share one native ST_B10 grid (EPSG:32643, 30 m, X0 ≡ Y0 ≡ 15 mod 30), offset half a pixel in x and y from the reference grid. Each lattice point therefore lies on a corner shared by four native pixels, and the original LST value is Earth Engine's default nearest-neighbour choice among them. The manuscript states this.
- **Values on the grid:** Landsat and Sentinel-2 values are obtained exactly as the original code obtains them: same masks, same daily mosaic, default nearest-neighbour resampling, and joint validity of LST, NDVI, NDBI and NDWI.
- **Reproduction gate:** the 1 × 1 footprint must reproduce the Stage 6 LST, NDVI and NDBI values at every lattice point and scene, to within 1e-6, and the set of valid (cell, scene) pairs must match exactly. If it does not, the run stops before 3 × 3 or 5 × 5 is computed, and the differences are reported. If the cause is a change in the source collections since the original extraction (for example reprocessed Landsat, Sentinel-2 or Cloud Score+ assets), the fraction of matching (cell, scene) values is reported. Experiment 9 then proceeds only as a comparison among footprints that were all re-extracted now, and is labelled as not reproducing the Stage 6 values.
- **Footprints:** 1 × 1 (30 m), 3 × 3 (90 m) and 5 × 5 (150 m) blocks of reference-grid cells centred on each lattice point's cell. A footprint is kept if at least 80% of its cells are jointly valid (≥ 8 of 9; ≥ 20 of 25); its value is the unweighted mean over jointly valid cells.
- **ERA5:** the original scene-level values (check 6.1), unchanged.
- **Models:** linear regression and XGBoost Primary, identical splits and settings, compared on records common to all three footprints, with coverage loss reported.

### Experiment 10 — Spatially independent neighbourhood
**Addresses:** R2 Major 10. **Data:** new extraction for a second Mumbai-region area.

**Candidate generation (finite and fixed):** buffer centres on a 0.025° grid of latitude 18.850–19.350° N × longitude 72.750–73.150° E (21 × 17 = 357 points).

**Eligibility, applied in order, with no model run on any candidate:**
1. Geodesic distance (WGS84 ellipsoid) between candidate centre and the study-area centre (19.07° N, 72.90° E) ≥ 10.0 km, **and** a computed intersection area of zero between the two 5 km buffers.
2. Built-up fraction (ESA WorldCover v200, 2021, class 50) within ±10 percentage points of the study area's 52.35% (check 6.4), i.e. 42.35–62.35%.
3. Water fraction (class 80) no more than 10 percentage points above the study area's 3.13% (check 6.4), i.e. at most 13.13%.

   For criteria 2 and 3, a fraction is the mean of the class indicator over the 5 km buffer at 10 m scale, computed exactly as in check 6.4.
4. Coverage under the original QA and matching rules, as recorded in check 6.1 (Landsat and Sentinel-2 masks and filters, daily mosaics with ≥ 80% valid coverage, the nearest mosaic within ±7 days, ≥ 60% common valid coverage): at least 12 accepted Landsat–Sentinel pairs in March–May 2021–2024 **and** at least 4 in March–May 2025. (Counts use QA and cloud metadata only, not LST values.)

**Choice:** the eligible candidate with built-up fraction closest to the study area's; ties go to the nearer candidate. **If none is eligible,** widen the built-up tolerance to ±15 points (37.35–67.35%) once; if still none, Experiment 10 is reported as infeasible with the full candidate table, and transferability is addressed as a limitation.

The candidate table (all 357 points with their distance, fractions and pair counts), the choice, and the chosen area's ERA5-Land grid overlap with the study area are logged in Section 7 before the chosen area's LST is extracted for modelling. ERA5 overlap is reported, not used in selection.

**Evaluation.** Four analyses, each reported separately and never pooled. "Original area" means the 3,435 study cells. "New area" means the chosen neighbourhood.

| # | Analysis | Fitted on | Evaluated on | What it tests |
|---|---|---|---|---|
| A | Retrospective spatial transfer | Original area, 2021–2024 | New area, 2021–2024 | Spatial transfer only. The years overlap and the two areas may share ERA5 cells and meteorology, so this is **not** temporally independent. It is labelled retrospective. |
| B | Spatial and temporal transfer | Original area, 2021–2024 | New area, 2025 | Spatial transfer to a later year |
| C | Transferred residual, local history | Residual model fitted on the original area, 2021–2024, with that area's leave-one-out centring; baseline is the new area's own cell climatology from its 2021–2024 records | New area, 2025 | Whether the residual correction transfers when local cell history exists |
| D | Local recalibration | Everything, residual model included, fitted on the new area, 2021–2024 | New area, 2025 | Local performance; not a transfer result |

Analyses A and B apply only to the models without cell history: linear regression, Random Forest, XGBoost and the Experiment 7 MLP. Cell-history methods (standalone climatology and the hybrids) appear only in C and D. They are never evaluated on new-area years that are part of their own climatology. Analyses C and D use the scene-weighted convention as primary and the unweighted convention as sensitivity, and apply the Experiment 1 history policy to the new area's cells. The 2025 original-area results were inspected before this design was fixed, so B, C and D are evaluations on uninspected new-area data. They are not tests on an uninspected year.

### Experiment 11 — Untouched 2026 temporal test
**Addresses:** R1.4 (independent check of the retrospective hybrid); R2 Major 5. **Data:** new extraction of March–May 2026 for the same 3,435 cells.

**Precondition:** before extraction, every author confirms in writing (check 6.5) that no 2026 LST, predictions or derived outcomes for the study area have been viewed or used. Otherwise the experiment is reported as non-independent.

**Fixed before extraction:**
- *Pipeline:* original QA and matching rule (primary); |Δt| ≤ 2 days computed from actual acquisition times as defined in Experiment 3 (secondary).
- *Training cutoff:* primary — refit on 2021–2025; secondary — the published 2021–2024 fits unchanged.
- *Models:* every published model; the hybrids under the scene-weighted convention (unweighted as sensitivity); the Experiment 7 MLP. Table B1 settings; no tuning on 2026.
- *Metrics:* pixel and scene-macro MAE/RMSE/R², bias, coverage, and **per-scene results in every case**.
- *Reporting convention:* ≥ 5 accepted scenes → scene-cluster intervals reported alongside per-scene results; 3–4 → point estimates and per-scene results, no intervals; < 3 → descriptive only. This is a reporting convention, not a claim that five scenes give reliable inference; with so few clusters, any interval is fragile and is described as such.
- *One evaluation.* Whatever the results, they are reported, and no analysis choice anywhere in the resubmission changes after they are seen.

---

## 5. Order, dependencies and reporting

| Step | Item | Depends on |
|---|---|---|
| 0 | Pre-registration checks (Section 6), then registration | author validation |
| 1 | Experiment 8 | registration |
| 2 | Experiment 1 | registration |
| 3 | Experiment 2 | registration |
| 4 | Experiment 4 | 2 |
| 5 | Experiment 5 | registration |
| 6 | Experiment 7 | registration |
| ∥ | Earth Engine: timestamps (3), footprints (9), Exp 10 candidate table then chosen area, 2026 (11, after check 6.5) | registration |
| 7 | Experiment 3 | timestamps |
| 8 | Experiment 6 | 1, 3, 5 |
| 9 | Experiments 9, 10, 11 | extraction; 1; 7 |

The 2026 extraction is opened only after every other experiment's analysis code is final.

**Reporting commitments.**
- Every pre-specified output is reported, including unfavourable ones, in the main text where it bears on a claim.
- The original retrospective 1.275 °C result is kept beside the harmonised result.
- Coverage loss is reported wherever data are removed.
- One status per reviewer comment (Not started / In progress / Response drafted / Complete), each linked to every experiment and manuscript section supporting it. No experiment marks a comment complete on its own. Drafted written responses count as drafted only after author review.
- Reviewer 3's suggested references are each located and assessed; relevant ones are cited with a stated purpose, the rest declined politely on scope. No report to the Editor-in-Chief at this stage.
- The 4–6-week timeline is a planning estimate, not a schedule.

---

## 6. Pre-registration checks (complete and log before registration, except 6.5)

| # | Check | Recorded result |
|---|---|---|
| 6.1 | Confirm from the original Earth Engine scripts: Landsat masks (QA_PIXEL bits, QA_RADSAT), Cloud Score+ threshold and SCL classes, index formulas and scales, ERA5-Land bands, reducer, scale and time windows, and the lattice origin and spacing. Note any difference from this protocol. | **Done 29 Nov 2026**, from Stage 5 (refined) and Stage 6 scripts plus a GEE metadata run; see `CHECK_6.1_REPORT.md`. Lattice: 3,435 points, all at x, y ≡ 75 (mod 150); sampling grid EPSG:32643, 30 m, zero translation; snapped centres equal lattice coordinates. Differences found are handled in Exp 2(a), 3, 9, 10 and 11 (v1.5). Script `10_GeoTwin_Rebuild_Export_v1` is a separate recovery rebuild, not the source of the reference dataset: the deposited file has the original 33 scenes, Sentinel-2 dates and ERA5 values exactly (report, Sections F–G). |
| 6.2 | Read and record X0, Y0 of the reference Landsat scene's ST_B10 projection (Experiment 9). | **Done 29 Nov 2026.** Reference scene LC08_148047_20210314: EPSG:32643, X0 = 111285, Y0 = 2196315, scale 30, −30. All 33 scenes share one grid (X0 ≡ Y0 ≡ 15 mod 30). |
| 6.3 | Record what is known of how the Table B1 Random Forest and XGBoost settings were chosen, or state that the history is undocumented. | **29 Nov 2026:** historical tuning process undocumented, unless an author supplies records before registration. |
| 6.4 | Compute the study area's WorldCover built-up and water fractions (Experiment 10). | **Done 29 Nov 2026.** ESA WorldCover v200: built-up 0.5235, water 0.0313 (mean of class indicator, 5 km buffer, 10 m). |
| 6.5 | **Before the 2026 extraction, not before registration:** written confirmation from every author that no 2026 outcomes have been viewed. | |

---

## 7. Amendment log

| Date | Item | Change | Reason | Before or after seeing affected results? |
|---|---|---|---|---|
| 2026-11-29 | Whole protocol | v1.0 → v1.1: registration; scenes as clusters; coverage reporting; within/between-scene evaluation; shift vs drift; Experiment 1 centring and preservation of 1.275 °C; Experiment 9 footprints; Experiment 10 selection rule; Experiment 11 author confirmation; no EIC report | Author validation review | Before — no experiment run on real data |
| 2026-11-29 | Whole protocol | v1.1 → v1.2: separate registration manifest; run validation, provenance and reproduction-first ordering; bootstrap definition; Exp 8 weighted reproduction; Exp 1 history policy; Exp 4 relationship diagnostics and drift test; Exp 5 KDE and PDP specification; Exp 6 1,000 resamples with Monte Carlo error; Exp 7 grouped training-length tuning and no equal-effort claim; Exp 9 affine grid and validity rule; Exp 10 candidate grid, coverage split and fallback; Exp 11 reporting caveat and secondary rule; pre-registration checks | Second author validation review | Before — no experiment run on real data |
| 2026-11-29 | Sections 2, 4 (Exp 10), 3 (Exp 4) | v1.2 → v1.3: year/split consistency check; `--protocol` required for production runs; new-or-empty output directory with explicit `--overwrite`; drift test treated as one family of 16 coefficients with Bonferroni-adjusted intervals (10,000 resamples), year-blocked sensitivity, three joint criteria, stated alternative explanations and no definitive drift claim; Exp 10 split into retrospective spatial transfer (A), spatial-and-temporal transfer (B), transferred residual with local history (C) and local recalibration (D), with the place of hybrid residual training specified | Third author validation review | Before — no experiment run on real data |
| 2026-11-29 | Section 2 (Language); Exp 4 | v1.3 → v1.4: formal relationship-change test removed (whole-year resamples could omit a period; the PDP sign criterion was undefined; VIFs cannot rule out collinearity; Bonferroni tails held about 16 draws). Exp 4 is now shift plus descriptive diagnostics: period-specific linear fits with within-period scene-cluster intervals, period-specific XGBoost partial dependence on identical inputs with a defined end-to-end summary, and correlations/VIFs as context only. No relationship-change or drift claim is permitted. | Fourth author validation review | Before — no experiment run on real data |
| 2026-11-29 | Sections 2, 6; Exp 2(a), 3, 9, 10, 11 | v1.4 → v1.5, from checks 6.1–6.4: post-overpass terminology and task labelling (Language); Exp 2(a) changed from counting to confirming one ERA5 value per scene, with the interaction caveat; Exp 3 Δt from actual granule times (stored `time_difference_days` not used), past-only defined over all mosaic granules, pre-overpass weather window [t − 3 h, t) added as sensitivity; Exp 9 reference grid changed from the native ST_B10 grid to the confirmed original sampling grid, with original nearest-neighbour extraction and a 1 × 1 reproduction gate; Exp 10 WorldCover thresholds fixed from check 6.4, with the computation and the original QA/matching rules specified; Exp 11 secondary rule uses actual times; Section 6 results recorded | Checks 6.1–6.4 and co-author review | Before — no experiment run on real data |
| 2026-11-29 | Sections 1, 2, 6 | v1.5 revised before circulation: reference dataset fixed by SHA-256 (`f5c5fab5b333…`, matching the deposit), with hash enforcement in production runs; check 6.1 closed after script 10 was reviewed and the dataset origin confirmed. A second Stage 7 copy (`d5f089a2…`) has identical science values but different extra columns, and its `spatial_cv_fold` labels are renumbered 0–4 (same assignment as 1–5); it is excluded so that every run uses one byte-identical file. | Dataset-origin check | Before — no experiment run on real data |
| 2026-11-29 | Exp 2 | v1.5 clarification before circulation: the weather-only panel has zero within-scene skill by construction in single-model evaluations (2024, 2025); in spatial CV, any non-zero value comes from different fold models and is not spatial skill. Found while testing the Experiment 2 script on synthetic data. | Synthetic test of the Exp 2 script | Before — no experiment run on real data |
| 2026-11-30 | Exp 4 | v1.5 → v1.6: common-support rule changed from all eight predictors to NDVI and NDBI only (common marginal spectral support); scene-level ranges reported, not filtered; record-level percentile convention stated; joint support of partial-dependence evaluations stated as not quantified; per-coefficient estimability against the full design, between-scene information diagnostic, and a predetermined interval-withholding and interpretation rule. Amendment record: `AMENDMENT_v1.6_Exp4_common_support.md` (rev. 3.1, final). | Under v1.5, all scene-level predictors restrict whole scenes. A predictor-only support check on the reference data (30 Nov 2026, no model fitted, no outcome used) retained 0/15, 0/10 and 4/8 scenes, so diagnostics (a)–(c) would have had no data. Design reviewed by a co-author over three revisions. | Before any Experiment 4 outcome-based diagnostic or model fit. Defect identified with synthetic data; a predictor-only support check on the reference data informed the amendment. |
| 2026-11-30 | Exp 3 | v1.6 Part B: (A1) pairwise comparison of each stricter rule with the original rule on that rule's retained scenes; (A2) combined past-only + [t − 3 h, t) configuration; registered all-rules comparison kept and reported, including zero 2025 coverage as a coverage limitation; amended results labelled "amended v1.6". Amendment record: `AMENDMENT_v1.6_Exp3_additions.md` (rev. 2.1, final). | Acquisition-time metadata (extraction `fba730ae…`) showed that the registered all-rules comparison has 0 scenes in 2025 and 2 in 2024, and that no registered configuration removes all post-overpass information. | After the acquisition-time metadata were known; before any outcome-based Experiment 3 computation. |
| | | | | |
