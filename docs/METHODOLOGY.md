# GeoTwin-Heat Methodology

## Study design

GeoTwin-Heat is a lightweight geospatial digital twin for urban land-surface temperature. The study uses a 5 km buffer centred approximately at 19.07° N, 72.90° E in Mumbai and focuses on March–May observations from 2021 through 2025.

## Stage 1 — Landsat LST processing

Landsat 8 and Landsat 9 Collection 2 Level-2 scenes were filtered to the study area and warm-season period. Product scale factors and pixel-quality masks were applied. The surface-temperature band was converted to degrees Celsius.

## Stage 2 — Sentinel-2 indices

Sentinel-2 Surface Reflectance Harmonized imagery was linked to Cloud Score+. Scene Classification Layer masks and a Cloud Score+ threshold were used to remove poor-quality pixels. NDVI, NDBI and NDWI were calculated, and same-day granules were mosaicked.

## Stage 3 — Temporal matching

Each Landsat observation was matched to the nearest accepted Sentinel-2 daily mosaic. The final quality criteria were a temporal difference of no more than five days and common spatial overlap of at least 60%.

## Stage 4 — ERA5-Land integration

ERA5-Land Hourly supplied near-overpass and lagged meteorological features. Variables included 2 m air temperature, dew point, relative humidity, wind speed, surface solar radiation, preceding-24-hour conditions and preceding-48-hour precipitation.

## Stage 5 — Multi-year refinement

The workflow was extended to 2021–2025. The initial 41 matched scene records were reduced to 33 quality-controlled records after applying final temporal and spatial-overlap requirements.

## Stage 6 — Fixed-location pixel sampling

A 150 m fixed spatial lattice with 3,435 cells was sampled at 30 m satellite resolution. Yearly Earth Engine exports were used to avoid concurrent-aggregation limits. The final merged dataset contains 105,251 pixel–scene records and 88 spatial blocks.

## Stage 7 — Leakage-safe preprocessing

The temporal split was fixed before model development:

- Training: 2021–2023
- Validation: 2024
- Independent test: 2025

Five spatial cross-validation folds were created using `spatial_block_id`. Z-score parameters were fitted using training data only. Scene-balanced sample weights were added so that scenes with more valid pixels did not dominate fitting. NDWI and highly collinear lagged-weather variables were excluded from the primary interpretable feature panel but retained in an extended comparison panel.

## Stage 8 — Baseline and GeoAI model training

The models were:

- Global-mean baseline
- Cell-climatology baseline
- Multiple Linear Regression
- Random Forest
- XGBoost Primary
- XGBoost Extended

Model selection used 2024 validation scene-macro MAE, with pixel RMSE as a tiebreaker. The 2025 test set was not used during selection. XGBoost Primary was selected, although Multiple Linear Regression generalised better in the independent 2025 period.

Primary features:

1. NDVI
2. NDBI
3. ERA5 overpass air temperature
4. ERA5 overpass relative humidity
5. ERA5 overpass wind speed
6. ERA5 overpass solar radiation
7. ERA5 preceding-48-hour precipitation
8. Day of year

## Stage 9 — Adaptation scenarios

The selected XGBoost model and a linear-regression sensitivity model were fitted on 2021–2024 and applied to 2024–2025 records. Scenario values were clipped to the 5th–95th percentile range of the model-fitting period.

Scenarios included moderate and strong greening, moderate and strong NDBI-based reflective-surface proxies, combined scenarios and a hotspot-targeted moderate scenario. Negative scenario-minus-baseline temperature represents model-estimated cooling.

The preferred reporting scenario is combined moderate adaptation. It produced 0.914 °C estimated cooling with XGBoost and 0.759 °C with linear regression. These outputs are counterfactual model responses, not causal intervention measurements.

## Stage 10 — Spatial outputs

Nine publication figures were exported at 600 dpi. The plotting environment used Tinos, a Times-compatible serif font, because the exact proprietary Times New Roman font file was unavailable in the execution environment.

## Validation principles

- Chronological train/validation/test separation
- Spatial-block cross-validation
- Scene-balanced fitting weights
- Independent 2025 test evaluation
- Explicit model-form sensitivity analysis
- Scene-level bootstrap intervals for scenarios
- No deletion of scientifically meaningful LST extremes solely because of an IQR flag

## Main limitations

- LST is not equivalent to air temperature.
- Only 33 accepted scenes are available, with three in 2021.
- ERA5-Land provides regional meteorological context rather than hyperlocal station measurements.
- Scenario perturbations alter selected input features while holding weather fixed.
- NDBI is a spectral proxy and not a direct roof-albedo parameter.
