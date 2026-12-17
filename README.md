# GeoTwin-Heat v1.2

**A multi-year Landsat–Sentinel-2–ERA5-Land dataset and GeoAI workflow for urban surface-temperature modelling and adaptation screening in Mumbai, India.**

> **What changed in v1.2.** This release adds the code, tests and outputs of Experiment 6 (uncertainty components), a revision analysis reported in the revised manuscript, in [`revision_analyses/exp6_uncertainty_components/`](revision_analyses/exp6_uncertainty_components/). Release v1.1 corrected the documentation to match the revised manuscript submitted to *IEEE Access*. Apart from these additions, the code, data, models, results and figures are unchanged from v1.0.0. See [`docs/CHANGELOG.md`](docs/CHANGELOG.md) and the notes under [Scenario outputs in this repository](#scenario-outputs-in-this-repository).

## Overview

GeoTwin-Heat is a reproducibility package for a lightweight, observation-driven geospatial digital twin of urban land-surface temperature (LST). It integrates Landsat Collection 2 Level-2 surface-temperature observations, Sentinel-2 surface-reflectance indices, Cloud Score+ quality information and ERA5-Land meteorological variables. The release includes quality-controlled scene inventories, fixed-location pixel samples, leakage-controlled modelling data, trained models, model-evaluation results, adaptation-scenario outputs and figures.

The study area is a 5 km buffer centred approximately at 19.07° N, 72.90° E in Mumbai, Maharashtra, India. The analysis covers the March–May pre-monsoon season for 2021–2025.

The implementation is a batch workflow: new observations are added by rerunning the pipeline, models are retrained rather than updated incrementally, and there is no automatic data feed or feedback to the physical system.

## Key dataset statistics

| Item | Value |
|---|---:|
| Accepted Landsat–Sentinel matched scenes | 33 |
| Pixel–scene records | 105,251 |
| Fixed spatial cells | 3,435 |
| Spatial blocks | 88 |
| Training period | 2021–2023 |
| Validation period | 2024 |
| Test period | 2025 |
| Training records | 47,627 |
| Validation records | 31,518 |
| Test records | 26,106 |

## Main findings (as reported in the revised manuscript)

- On 2024 validation, XGBoost primary and multiple linear regression differed by only −0.007 °C in scene-macro MAE (paired scene-bootstrap 95% interval −0.303 to 0.279 °C). XGBoost primary was retained as the nonlinear reference under the predeclared rule, not because it was clearly better.
- The XGBoost primary model had an out-of-fold spatial-CV R² of approximately 0.598.
- On the 2025 test, linear regression had lower observed MAE than XGBoost primary (2.377 against 2.653 °C; R² 0.362 against 0.235).
- At recurring cells, a cell climatology reached 2025 MAE 1.449 °C. A climatology-plus-linear-residual model, specified after the 2025 results were known, reached 1.275 °C, but its added benefit over climatology was uncertain in a harmonised comparison under a registered protocol.
- With the corrected scenario implementation, the combined moderate scenario gave model-estimated cooling of 0.985 °C with XGBoost and 0.808 °C with linear regression (2024–2025 records). These are comparative model responses, not causal intervention effects.

The 2025 test uses recurring cells that also occur in the training data, so it does not establish transfer to new locations.

## Scenario outputs in this repository

The Stage 9 script and outputs in `code/python/stage9_simulate_adaptation.py`, `results/stage9_scenarios/` and the Stage 10 figures are **kept exactly as released in v1.0.0** for provenance. They give combined moderate cooling of about 0.914 °C (XGBoost) and 0.759 °C (linear regression). The original script clips perturbed values to the 5th–95th percentile range of the 2021–2024 model-fitting data.

For the revised manuscript, the scenarios were recomputed with a corrected implementation that caps each change in the requested direction only, so baseline values already outside the 5th–95th percentile range are not moved into it. That implementation and its outputs (0.985 and 0.808 °C) are in the corrected numerical supplement on IEEE DataPort (see below). **Use the DataPort files, not the Stage 9 files here, to reproduce the scenario results in the revised manuscript.**

The header of the original Stage 9 script describes NDBI reduction as an "urban-material/reflectivity spectral proxy". That wording is superseded: NDBI reduction is a spectral sensitivity scenario (lower built-up spectral intensity). It is not a proxy for reflectivity or roof albedo, and it is not a cool-roof simulation.

## Information timing

The stored `landsat_date` and `sentinel_date` fields are calendar dates. Acquisition times re-exported for the revision show gaps of up to 5.0 days between a Landsat overpass and its matched Sentinel-2 granules, and in 18 of the 33 accepted pairs the Sentinel-2 imagery was acquired after the overpass. The three-hour ERA5-Land "overpass" mean also includes hours after the overpass. The results therefore describe retrospective estimation of observed scenes, not prediction using only information available at the overpass time.

## Revision analyses

[`revision_analyses/exp6_uncertainty_components/`](revision_analyses/exp6_uncertainty_components/) contains the script, 36 tests, registered protocol, design note and complete outputs of Experiment 6, which separates the uncertainty components of the scenario-cooling and accuracy results (Supplementary Section S10 of the revised manuscript; step E of its Algorithm 1). Its README explains how to rerun it. The other revision analyses are described in the manuscript's Supplementary Material; their verification code is in the IEEE DataPort supplement.

## Repository structure

```text
GeoTwin-Heat/
├── data/                 Curated scene, pixel and modelling datasets (Git LFS)
├── code/                 Google Earth Engine and Python scripts (as released in v1.0.0)
├── preprocessing/        Preprocessing manifest and EDA report
├── models/               Serialized trained-model bundles (Git LFS)
├── results/              Stage 8 model results and original Stage 9 scenario outputs
├── figures/              Figures exported at 600 dpi with the original Stage 9 outputs
├── docs/                 Data dictionary, methodology, reproduction guide and changelog
├── revision_analyses/    Experiment 6 code, tests and outputs (added in v1.2)
├── FILE_MANIFEST.csv     File inventory with sizes and SHA-256 hashes
└── SHA256SUMS.txt        Integrity checksums
```

## Quick start

Large files (`*.csv`, `*.joblib`, `*.xlsx`, `*.png`) are stored with Git LFS. Install Git LFS before cloning, or run `git lfs pull` after cloning; otherwise the data files are small pointer files and the integrity check fails.

```bash
git lfs install
git clone https://github.com/nilkamalpmore/GeoTwin-Heat.git
cd GeoTwin-Heat
git lfs pull
sha256sum -c SHA256SUMS.txt
```

### 1. Create a Python environment

```bash
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 2. Re-run model training

```bash
python code/python/stage8_train_models.py
```

The script reads `data/final/geotwin_stage7_modeling_dataset_2021_2025.csv` and writes model outputs under `results/stage8_model_training/` and `models/`.

### 3. Re-run the original adaptation scenarios

```bash
python code/python/stage9_simulate_adaptation.py
```

This reproduces the original v1.0.0 scenario outputs (see [Scenario outputs in this repository](#scenario-outputs-in-this-repository)). The corrected scenario results in the revised manuscript come from the IEEE DataPort supplement.

### 4. Google Earth Engine workflow

Run the scripts in the Earth Engine Code Editor in this order:

1. `code/gee/07_MultiYear_Weather_Integration.js` — original multi-year workflow retained for provenance.
2. `code/gee/07_MultiYear_Weather_Integration_Refined.js` — final scene-quality filtering.
3. `code/gee/09_Stage6_Pixel_Sample_Dataset_Batched.js` — yearly batched pixel-sample exports.

The final modelling release uses the refined Stage 5 inventory and the batched Stage 6 samples. The scripts that merge the yearly exports and build the Stage 7 modelling dataset are not part of this repository; their outputs and the preprocessing manifest are.

## Data sources and acknowledgement

This package contains derived research data, not raw satellite archives. Users should acknowledge the original providers:

- USGS Landsat Collection 2 Level-2
- ESA/Copernicus Sentinel-2 Surface Reflectance Harmonized
- Google Cloud Score+
- ECMWF ERA5-Land Hourly
- Google Earth Engine

Provider terms remain applicable to the original source data.

## Data and code availability

- **GitHub release:** `https://github.com/nilkamalpmore/GeoTwin-Heat/releases/tag/v1.2` (v1.1: documentation aligned with the revised manuscript)
- **IEEE DataPort (corrected numerical supplement, 4 October 2026):** doi:[10.21227/1x8p-m641](https://doi.org/10.21227/1x8p-m641). It contains the prepared modelling dataset and preprocessing manifest, reproduced model outputs, the corrected scenario implementation and outputs, diagnostic results and checksums. Download requires IEEE DataPort authentication.

## Recommended citation

Use `CITATION.cff` (GitHub shows it under "Cite this repository"). After the article is published, please cite the article as well.

## Licences

- Source code: MIT License (`LICENSE_CODE.txt`)
- Original derived dataset, documentation and result tables: CC BY 4.0 (`LICENSE_DATA.txt`), to the extent that the authors hold rights in the derived compilation.
- Third-party source-data terms remain applicable.

## Integrity verification

Linux/macOS (after `git lfs pull`):

```bash
sha256sum -c SHA256SUMS.txt
```

Windows PowerShell can verify individual files with:

```powershell
Get-FileHash -Algorithm SHA256 path\to\file
```

## Important scientific limitations

1. Landsat LST is surface temperature, not near-surface air temperature or human thermal comfort. The thermal band is acquired at about 100 m and distributed on a 30 m grid; neighbouring sample points are not claimed to be thermally independent.
2. The study contains 33 accepted scenes; 2021 has only three. The 105,251 rows are not 105,251 independent observations.
3. Transfer outside the study area has not been established beyond one neighbourhood 10 km away, where transfer varied by model.
4. NDBI reduction is a spectral sensitivity scenario. It is not a proxy for reflectivity or roof albedo and not a cool-roof simulation.
5. Scenario estimates are comparative model responses with weather held fixed. They are not causal effects and should not be presented as guaranteed realised cooling.
6. Results describe retrospective estimation; some predictors were observed after the Landsat overpass (see [Information timing](#information-timing)).
