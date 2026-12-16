# GeoTwin-Heat Reproducibility Guide

## 1. Verify the package

From the package root, after downloading the Git LFS files (`git lfs install` and `git lfs pull`; without them the large files are pointer files and the check fails):

```bash
sha256sum -c SHA256SUMS.txt
```

`SHA256SUMS.txt` intentionally does not contain a checksum for itself.

## 2. Software environment

Recommended:

- Python 3.11 or newer
- Google Earth Engine Code Editor access
- At least 16 GB RAM for local model reproduction

Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 3. Reproduce Earth Engine datasets

Open the Google Earth Engine Code Editor and create separate scripts with the contents of the files in `code/gee/`.

### 3.1 Original multi-year inventory

Run:

```text
07_MultiYear_Weather_Integration.js
```

This script is retained as the original multi-year implementation and audit trail.

### 3.2 Final refined inventory

Run:

```text
07_MultiYear_Weather_Integration_Refined.js
```

Expected high-level result:

- 33 final accepted scene records across 2021–2025
- Maximum stored calendar-date separation below five days (actual acquisition-time gaps reach 5.0 days; see `docs/METHODOLOGY.md`)
- Minimum common valid overlap above 60%

### 3.3 Batched yearly pixel exports

Run:

```text
09_Stage6_Pixel_Sample_Dataset_Batched.js
```

The script creates five yearly tasks. Run them one at a time in the order 2021 to 2025. The expected fixed sample-point count is 3,435.

The already merged outputs are included under `data/final/` and yearly exports under `data/yearly_exports/`.

## 4. Reproduce model training

Run from the repository root:

```bash
python code/python/stage8_train_models.py
```

Inputs:

- `data/final/geotwin_stage7_modeling_dataset_2021_2025.csv`
- `preprocessing/geotwin_stage7_preprocessing_manifest.json`

Outputs are written to:

- `results/stage8_model_training/`
- `models/geotwin_stage8_selected_model_bundle.joblib`

Expected selected model:

```text
XGBoost Primary
```

Small floating-point differences can occur across operating systems and library builds, but the overall ranking and metrics should be close to the supplied result files.

## 5. Reproduce adaptation scenarios

Run:

```bash
python code/python/stage9_simulate_adaptation.py
```

Inputs:

- Stage 7 modelling dataset
- Stage 8 selected model bundle
- Stage 7 preprocessing manifest

Outputs are written to:

- `results/stage9_scenarios/`
- `models/geotwin_stage9_linear_sensitivity_model.joblib`

Expected combined-moderate effects for 2024–2025 from this original script:

- XGBoost: approximately 0.914 °C cooling
- Linear regression: approximately 0.759 °C cooling

The revised manuscript reports 0.985 °C and 0.808 °C from the corrected scenario implementation in the IEEE DataPort supplement (doi:10.21227/1x8p-m641). Use that implementation to reproduce the manuscript's scenario results.

## 6. Publication figures

The supplied figures are in `figures/stage10_600dpi/`. All PNG files were exported at 600 dpi. Refer to `geotwin_stage10_figure_manifest.csv` for captions. These figures were made from the original Stage 9 outputs; the figures in the revised manuscript use the corrected scenario outputs.

## 7. GitHub preparation

After extracting the package into the root of a Git repository, configure Git LFS before the first large-file commit:

```bash
git lfs install
git lfs track "*.csv"
git lfs track "*.joblib"
git lfs track "*.xlsx"
git lfs track "*.png"
git add .gitattributes
```

Then commit and push in manageable groups.

## 8. IEEE DataPort preparation

Completed. The corrected numerical supplement is published on IEEE DataPort (doi:10.21227/1x8p-m641). The checklist used before publishing was:

1. Replace GitHub and DOI placeholders in `README.md` and `CITATION.cff`.
2. Add all authors and affiliations.
3. Confirm data and code licences with the institution and co-authors.
4. Confirm that no credentials or unpublished manuscript drafts are present.
5. Upload the ZIP and use the generated IEEE DataPort DOI in the article.

## 9. Integrity and provenance

- `FILE_MANIFEST.csv` records file path, size, format, row count where applicable, description and SHA-256 hash.
- `SHA256SUMS.txt` supports command-line integrity checking.
- JSON manifests document preprocessing, model selection and scenario assumptions.
