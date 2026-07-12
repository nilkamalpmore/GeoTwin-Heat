# GeoTwin-Heat v1.0.0

**A multi-year Landsat–Sentinel-2–ERA5-Land dataset and GeoAI workflow for urban surface-temperature modelling and adaptation assessment in Mumbai, India.**

## Overview

GeoTwin-Heat is a reproducibility package for a lightweight geospatial digital twin of urban land-surface temperature. It integrates Landsat Collection 2 Level-2 surface-temperature observations, Sentinel-2 surface-reflectance indices, Cloud Score+ quality information and ERA5-Land meteorological variables. The release includes quality-controlled scene inventories, fixed-location pixel samples, leakage-safe modelling data, trained models, model-evaluation results, counterfactual adaptation-scenario outputs and publication figures.

The study area is a 5 km buffer centred approximately at 19.07° N, 72.90° E in Mumbai, Maharashtra, India. The analysis covers the March–May warm season for 2021–2025.

## Key dataset statistics

| Item | Value |
|---|---:|
| Accepted Landsat–Sentinel matched scenes | 33 |
| Pixel–scene records | 105,251 |
| Fixed spatial cells | 3,435 |
| Spatial blocks | 88 |
| Training period | 2021–2023 |
| Validation period | 2024 |
| Independent test period | 2025 |
| Training records | 47,627 |
| Validation records | 31,518 |
| Test records | 26,106 |

## Main findings represented in this release

- XGBoost Primary was selected using the 2024 validation set.
- The selected model obtained an out-of-fold spatial-CV R² of approximately 0.598.
- On the 2025 independent test set, XGBoost Primary achieved RMSE 3.361 °C and R² 0.235.
- Multiple Linear Regression showed better 2025 temporal robustness than the validation-selected XGBoost model.
- The combined moderate adaptation scenario produced model-estimated cooling of 0.914 °C with XGBoost and 0.759 °C with the linear sensitivity model.
- Scenario outputs are counterfactual model responses, not measured causal intervention effects.

## Repository structure

```text
GeoTwin-Heat-v1.0.0/
├── data/                 Curated scene, pixel and modelling datasets
├── code/                 Google Earth Engine and Python scripts
├── preprocessing/        Leakage-safe preprocessing manifest and EDA report
├── models/               Serialized trained-model bundles
├── results/              Stage 8 model results and Stage 9 scenario outputs
├── figures/              Publication figures exported at 600 dpi
├── docs/                 Data dictionary, methodology and reproduction guide
├── FILE_MANIFEST.csv     File inventory with sizes and SHA-256 hashes
└── SHA256SUMS.txt        Integrity checksums
```

## Quick start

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

### 3. Re-run adaptation scenarios

```bash
python code/python/stage9_simulate_adaptation.py
```

The script uses the Stage 8 model bundle and writes scenario outputs under `results/stage9_scenarios/`.

### 4. Google Earth Engine workflow

Run the scripts in the Earth Engine Code Editor in this order:

1. `code/gee/07_MultiYear_Weather_Integration.js` — original multi-year workflow retained for provenance.
2. `code/gee/07_MultiYear_Weather_Integration_Refined.js` — final scene-quality filtering.
3. `code/gee/09_Stage6_Pixel_Sample_Dataset_Batched.js` — yearly batched pixel-sample exports.

The final modelling release uses the refined Stage 5 inventory and the batched Stage 6 samples.

## Data sources and acknowledgement

This package contains derived research data, not raw satellite archives. Users should acknowledge the original providers:

- USGS Landsat Collection 2 Level-2
- ESA/Copernicus Sentinel-2 Surface Reflectance Harmonized
- Google Cloud Score+
- ECMWF ERA5-Land Hourly
- Google Earth Engine

Provider terms remain applicable to the original source data.

## Data and code availability

- **GitHub release:** `https://github.com/REPLACE_WITH_USERNAME/GeoTwin-Heat/releases/tag/v1.0.0`
- **IEEE DataPort DOI:** `REPLACE_WITH_IEEE_DATAPORT_DOI`

Replace both placeholders before the repository and dataset are cited in an article.

## Recommended citation

Use `CITATION.cff` or cite the IEEE DataPort DOI after publication. Add all co-authors and institutional details before creating the public release.

## Licences

- Source code: MIT License (`LICENSE_CODE.txt`)
- Original derived dataset, documentation and result tables: CC BY 4.0 (`LICENSE_DATA.txt`), to the extent that the authors hold rights in the derived compilation.
- Third-party source-data terms remain applicable.

## Integrity verification

Linux/macOS:

```bash
sha256sum -c SHA256SUMS.txt
```

Windows PowerShell can verify individual files with:

```powershell
Get-FileHash -Algorithm SHA256 path\to\file
```

## Important scientific limitations

1. Landsat LST is surface temperature, not near-surface air temperature or human thermal comfort.
2. The study contains 33 accepted scenes; 2021 has only three accepted observations.
3. Model evaluation is temporally and spatially structured, but transfer outside the Mumbai study area has not been established.
4. NDBI reduction is an urban-material/reflectivity spectral proxy and not a direct physical cool-roof albedo simulation.
5. Adaptation estimates are model-based counterfactuals and should not be presented as guaranteed realised cooling.
