# Changelog

All notable changes to the public GeoTwin-Heat reproducibility package are recorded here.

## [1.2] — 2026-12-17

Adds the Experiment 6 revision analysis. Existing files are unchanged apart from this changelog, `README.md`, `CITATION.cff` and the integrity files.

### Added

- `revision_analyses/exp6_uncertainty_components/`: analysis script (SHA-256 f66e2c06…), 36 unit and integration tests, registered protocol v1.6, design note, README, and all outputs and the console log of the run reported in the manuscript (16 December 2026).

### Changed

- `README.md`: new "Revision analyses" section; repository structure and release link updated.
- `CITATION.cff`: version 1.2.
- `FILE_MANIFEST.csv` and `SHA256SUMS.txt`: new files registered.

## [1.1] — 2026-12-17

Documentation release to match the revised manuscript submitted to *IEEE Access*. Code, data, models, results and figures are unchanged from 1.0.0.

### Changed

- `README.md`, `docs/METHODOLOGY.md`, `docs/REPRODUCIBILITY_GUIDE.md`: the original Stage 9 scenario outputs (combined moderate cooling 0.914 / 0.759 °C) are identified as superseded for the revised manuscript, which uses a corrected, direction-capped implementation (0.985 / 0.808 °C) deposited on IEEE DataPort (doi:10.21227/1x8p-m641).
- NDBI reduction is described as a spectral sensitivity scenario, not a reflectivity or roof-albedo proxy; this supersedes the wording in the header of `code/python/stage9_simulate_adaptation.py`, which is left unchanged.
- Model comparison wording: linear regression had lower observed 2025 MAE; it is no longer described as more robust or as generalising better. Scenario outputs are described as comparative model responses, not counterfactual or causal effects.
- Temporal matching: the five-day criterion is stated as a calendar-date difference; acquisition-time gaps reach 5.0 days and 18 of 33 pairs use Sentinel-2 imagery acquired after the overpass.
- Placeholders replaced: IEEE DataPort DOI and the GitHub release link.
- `CITATION.cff`: all seven authors with ORCIDs; current article title; DataPort DOI; version 1.1.
- `FILE_MANIFEST.csv` and `SHA256SUMS.txt` regenerated for the changed text files.
- README: Git LFS instructions added (`git lfs pull` is required before `sha256sum -c`).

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
