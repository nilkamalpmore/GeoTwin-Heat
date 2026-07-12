# Changelog

All notable changes to the public GeoTwin-Heat reproducibility package are recorded here.

## [1.0.0] — 2026-07-12

### Added

- Refined 2021–2025 Landsat–Sentinel-2–ERA5-Land scene inventory.
- Five yearly Stage 6 pixel-sample exports.
- Merged 105,251-record pixel–scene dataset.
- Leakage-safe Stage 7 modelling dataset and preprocessing manifest.
- Spatial cross-validation, validation and independent-test model results.
- Serialized XGBoost and linear-sensitivity models.
- Adaptation-scenario summaries, scene effects and cell-level spatial effects.
- Nine 600-dpi publication figures and caption manifest.
- Data dictionary, methodology and reproducibility documentation.
- File manifest and SHA-256 integrity checks.

### Quality-control decisions

- Final matched-scene temporal difference limited to five days.
- Final common valid overlap required to be at least 60%.
- Chronological split fixed as 2021–2023 train, 2024 validation and 2025 independent test.
- Five spatial folds assigned by spatial block.
- XGBoost Primary selected only on 2024 validation data.
- Scenario feature perturbations clipped to model-fitting-period 5th–95th percentiles.

### Known limitations

- 2021 contains only three accepted scenes.
- Surface temperature is the target; air-temperature claims are not supported.
- Exact Times New Roman was unavailable during figure rendering; Tinos was used as a Times-compatible substitute.
