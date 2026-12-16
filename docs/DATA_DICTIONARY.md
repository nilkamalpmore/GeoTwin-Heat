# GeoTwin-Heat Data Dictionary

## Scope

This dictionary describes the principal columns used in the final scene inventory, pixel-sample dataset and leakage-safe modelling dataset. Units are included where applicable.

## Identifiers and spatial fields

| Field | Type / unit | Description |
|---|---|---|
| `cell_id` | string | Stable identifier for a fixed 150 m sampling-lattice point. |
| `spatial_block_id` | string | Approximately 1 km spatial grouping used for blocked cross-validation. |
| `spatial_cv_fold` | integer, 0–4 | Five-fold spatial cross-validation assignment derived from `spatial_block_id`. |
| `utm_x_m`, `utm_y_m` | metres | Projected sampling-point coordinates used during grid construction. |
| `longitude`, `latitude` | decimal degrees | WGS84 coordinates of the sampling point. |
| `sample_spacing_m` | metres | Nominal spacing of the fixed sampling lattice; 150 m in this release. |

## Temporal and split fields

| Field | Type / unit | Description |
|---|---|---|
| `analysis_year` | integer | Calendar year of the Landsat observation. |
| `dataset_split` | category | `train` for 2021–2023, `validation` for 2024 and `test` for 2025. |
| `landsat_date` | YYYY-MM-DD | Landsat acquisition date. |
| `sentinel_date` | YYYY-MM-DD | Acquisition date of the nearest accepted Sentinel-2 daily mosaic. |
| `month` | integer | Landsat acquisition month. |
| `day_of_year` | integer | Landsat acquisition day within the year. |
| `time_difference_days` | days | Absolute Landsat–Sentinel separation computed from stored calendar dates. Final accepted records are within five days. It is not a verified acquisition-time lag. |

## Scene and quality fields

| Field | Type / unit | Description |
|---|---|---|
| `landsat_scene_id` | string | Stable Landsat scene identifier used throughout the workflow. |
| `landsat_satellite` | string | Landsat platform, such as Landsat 8 or Landsat 9. |
| `landsat_cloud_cover` | percent | Catalogue-level cloud-cover metadata for the Landsat scene. Pixel-level QA masking was also applied. |
| `sentinel_valid_coverage_percent` | percent | Percentage of study area retained in the accepted Sentinel-2 daily mosaic. |
| `common_valid_pixel_count` | integer | Count of pixels simultaneously valid for the matched satellite layers. |
| `overlap_coverage_percent` | percent | Valid common Landsat–Sentinel coverage. Final accepted records are at least 60%. |
| `scene_sample_count` | integer | Number of valid pixel samples retained for the scene. |
| `scene_balanced_weight` | numeric | Mean scene count divided by the current scene count, giving each scene equal total fitting influence. |
| `lst_iqr_outlier_flag` | Boolean / integer | Indicates LST values outside training-derived 1.5×IQR thresholds; values are retained. |
| `surface_index_boundary_flag` | Boolean / integer | Flags spectral-index observations close to selected boundary limits. |

## Target and surface-index fields

| Field | Type / unit | Description |
|---|---|---|
| `LST_C` | °C | Pixel-level Landsat Collection 2 Level-2 land-surface temperature target. |
| `lst_mean_c` | °C | Scene-level mean LST. |
| `NDVI`, `ndvi_mean` | unitless | Normalized Difference Vegetation Index and its scene mean. |
| `NDBI`, `ndbi_mean` | unitless | Normalized Difference Built-up Index and its scene mean. |
| `NDWI`, `ndwi_mean` | unitless | Normalized Difference Water Index and its scene mean. |

## ERA5-Land meteorological fields

| Field | Type / unit | Description |
|---|---|---|
| `era5_overpass_air_temp_c` | °C | Mean ERA5-Land 2 m air temperature in the near-overpass window. |
| `era5_overpass_dewpoint_c` | °C | Mean ERA5-Land 2 m dew-point temperature in the near-overpass window. |
| `era5_overpass_rh_pct` | percent | Relative humidity derived from air and dew-point temperature. |
| `era5_overpass_wind_m_s` | m s⁻¹ | Wind speed derived from ERA5-Land u and v components. |
| `era5_overpass_solar_w_m2` | W m⁻² | Near-overpass downward surface solar radiation converted from hourly energy. |
| `era5_24h_air_temp_mean_c` | °C | Mean air temperature during the preceding 24 hours. |
| `era5_24h_air_temp_max_c` | °C | Maximum air temperature during the preceding 24 hours. |
| `era5_24h_rh_mean_pct` | percent | Mean relative humidity during the preceding 24 hours. |
| `era5_24h_wind_mean_m_s` | m s⁻¹ | Mean wind speed during the preceding 24 hours. |
| `era5_48h_precip_mm` | mm | Accumulated ERA5-Land precipitation during the preceding 48 hours. |
| `era5_6h_solar_mean_w_m2` | W m⁻² | Mean downward surface solar radiation during the preceding six hours. |

## Training-standardised fields

The modelling dataset contains training-fitted z-score columns with the suffix `_z_train`. For feature `x`, the transformation is:

```text
z = (x - training_mean) / training_standard_deviation
```

The training means and standard deviations are stored in `preprocessing/geotwin_stage7_preprocessing_manifest.json`. No validation or test information was used to fit these parameters.

## Summary-table fields

| Field | Description |
|---|---|
| `accepted_scenes` | Number of quality-filtered satellite scene pairs in the year. |
| `pixel_records` | Number of valid pixel–scene observations. |
| `unique_cells` | Number of distinct fixed sampling cells represented. |
| `spatial_blocks` | Number of distinct spatial blocks. |
| `valid_sample_percentage` | Retained records divided by scene count × 3,435 fixed points. |
| `missing_values` | Count of missing values found during validation. |
| `duplicate_keys` | Duplicate count for the key `(analysis_year, landsat_scene_id, cell_id)`. |

## Scenario-result fields

| Field | Description |
|---|---|
| `scenario_id`, `scenario_name` | Stable scenario identifier and human-readable name. |
| `baseline_predicted_lst_c` | Model prediction using observed feature values. |
| `scenario_predicted_lst_c` | Model prediction after applying the scenario perturbation. |
| `mean_delta_c` | Scenario minus baseline temperature. Negative values indicate model-estimated cooling. |
| `cooling_magnitude_c` | Negative of `mean_delta_c`; positive values represent estimated cooling. |
| `scene_bootstrap_ci_low_c`, `scene_bootstrap_ci_high_c` | Scene-resampling 95% interval for the mean temperature change. |
| `cooling_frequency` | Fraction of evaluated observations for which the scenario prediction is lower than baseline. |

## Missing values and duplicates

The final merged Stage 6 and Stage 7 datasets contain no missing values and no duplicate scene–cell keys according to the validation workflow.
