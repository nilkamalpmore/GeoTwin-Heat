#!/usr/bin/env python3
"""GeoTwin-Heat Stage 9: adaptation-scenario simulation.

Required inputs in the same folder:
- geotwin_stage7_modeling_dataset_2021_2025.csv
- geotwin_stage8_selected_model_bundle.joblib
- geotwin_stage7_preprocessing_manifest.json

Outputs:
- geotwin_stage9_scenario_summary.csv
- geotwin_stage9_scene_scenario_effects.csv
- geotwin_stage9_cell_scenario_effects_xgboost.csv
- geotwin_stage9_scenario_feature_changes.csv
- geotwin_stage9_scenario_manifest.json
- geotwin_stage9_linear_sensitivity_model.joblib

Interpretation:
Negative scenario-minus-baseline temperature change denotes model-estimated
cooling. These are counterfactual model responses, not observed causal effects.
NDBI reduction is used only as an urban-material/reflectivity spectral proxy.
"""

import csv
import json
import os
from collections import defaultdict
from datetime import datetime

import joblib
import numpy as np
from sklearn.linear_model import LinearRegression

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = ROOT / 'data' / 'final' / 'geotwin_stage7_modeling_dataset_2021_2025.csv'
BUNDLE_FILE = ROOT / 'models' / 'geotwin_stage8_selected_model_bundle.joblib'
PREPROCESS_FILE = ROOT / 'preprocessing' / 'geotwin_stage7_preprocessing_manifest.json'
RESULT_DIR = ROOT / 'results' / 'stage9_scenarios'
MODEL_DIR = ROOT / 'models'
RESULT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

SUMMARY_FILE = RESULT_DIR / 'geotwin_stage9_scenario_summary.csv'
SCENE_FILE = RESULT_DIR / 'geotwin_stage9_scene_scenario_effects.csv'
CELL_FILE = RESULT_DIR / 'geotwin_stage9_cell_scenario_effects_xgboost.csv'
FEATURE_FILE = RESULT_DIR / 'geotwin_stage9_scenario_feature_changes.csv'
MANIFEST_FILE = RESULT_DIR / 'geotwin_stage9_scenario_manifest.json'
LR_FILE = MODEL_DIR / 'geotwin_stage9_linear_sensitivity_model.joblib'

bundle = joblib.load(BUNDLE_FILE)
features = bundle["features"]
xgb_model = bundle["model_fit_2021_2024_for_2025_test"]

required = [
    "dataset_split", "analysis_year", "cell_id", "spatial_block_id",
    "landsat_scene_id", "landsat_date", "longitude", "latitude",
    "scene_balanced_weight", "LST_C"
] + features

raw = {c: [] for c in required}
with open(DATA_FILE, newline="", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    absent = [c for c in required if c not in reader.fieldnames]
    if absent:
        raise ValueError(f"Missing required columns: {absent}")
    for row in reader:
        for column in required:
            raw[column].append(row[column])

split = np.array(raw["dataset_split"], dtype=object)
year = np.array(raw["analysis_year"], dtype=int)
cell = np.array(raw["cell_id"], dtype=object)
block = np.array(raw["spatial_block_id"], dtype=object)
scene = np.array(raw["landsat_scene_id"], dtype=object)
date = np.array(raw["landsat_date"], dtype=object)
longitude = np.array(raw["longitude"], dtype=float)
latitude = np.array(raw["latitude"], dtype=float)
weights = np.array(raw["scene_balanced_weight"], dtype=float)
target = np.array(raw["LST_C"], dtype=float)
X = np.column_stack([np.array(raw[f], dtype=float) for f in features])

trainval = np.where((split == "train") | (split == "validation"))[0]
evaluation = np.where((split == "validation") | (split == "test"))[0]

lr_model = LinearRegression()
lr_model.fit(X[trainval], target[trainval], sample_weight=weights[trainval])
joblib.dump({
    "stage": "Stage 9 - adaptation scenario sensitivity",
    "model_name": "Multiple Linear Regression sensitivity model",
    "features": features,
    "fit_period": "2021-2024",
    "model": lr_model,
    "target": "LST_C",
}, LR_FILE, compress=3)

feature_index = {name: idx for idx, name in enumerate(features)}
ndvi_idx = feature_index["NDVI"]
ndbi_idx = feature_index["NDBI"]
ndvi_low, ndvi_high = np.quantile(X[trainval, ndvi_idx], [0.05, 0.95])
ndbi_low, ndbi_high = np.quantile(X[trainval, ndbi_idx], [0.05, 0.95])

scenarios = [
    ("baseline", "Observed-feature baseline", 0.00, 0.00, 1.00),
    ("greening_moderate", "Moderate greening", 0.05, 0.00, 1.00),
    ("greening_strong", "Strong greening", 0.10, 0.00, 1.00),
    ("reflective_proxy_moderate", "Moderate reflective-surface proxy", 0.00, -0.05, 1.00),
    ("reflective_proxy_strong", "Strong reflective-surface proxy", 0.00, -0.10, 1.00),
    ("combined_moderate", "Combined moderate adaptation", 0.05, -0.05, 1.00),
    ("combined_strong", "Combined strong adaptation", 0.10, -0.10, 1.00),
    ("hotspot_targeted_moderate", "Hotspot-targeted moderate adaptation", 0.05, -0.05, 0.20),
]

eval_X = X[evaluation].copy()
eval_year = year[evaluation]
eval_cell = cell[evaluation]
eval_block = block[evaluation]
eval_scene = scene[evaluation]
eval_date = date[evaluation]
eval_lon = longitude[evaluation]
eval_lat = latitude[evaluation]
eval_weights = weights[evaluation]

models = {
    "XGBoost Primary": xgb_model,
    "Linear Regression Sensitivity": lr_model,
}
baseline = {name: model.predict(eval_X) for name, model in models.items()}

hot_mask = np.zeros(len(evaluation), dtype=bool)
for scene_id in np.unique(eval_scene):
    m = eval_scene == scene_id
    cutoff = np.quantile(baseline["XGBoost Primary"][m], 0.80)
    hot_mask[m] = baseline["XGBoost Primary"][m] >= cutoff

def wmean(values, w):
    return float(np.average(values, weights=w))

def bootstrap_scene_ci(delta, scene_ids, w, repetitions=2000, seed=42):
    unique = np.unique(scene_ids)
    scene_delta = []
    scene_weight = []
    for scene_id in unique:
        m = scene_ids == scene_id
        scene_delta.append(wmean(delta[m], w[m]))
        scene_weight.append(float(np.sum(w[m])))
    scene_delta = np.asarray(scene_delta)
    scene_weight = np.asarray(scene_weight)
    rng = np.random.default_rng(seed)
    estimates = np.empty(repetitions)
    for i in range(repetitions):
        selected = rng.integers(0, len(unique), size=len(unique))
        estimates[i] = np.average(scene_delta[selected], weights=scene_weight[selected])
    return float(np.quantile(estimates, 0.025)), float(np.quantile(estimates, 0.975))

def write_csv(path, rows):
    if not rows:
        raise ValueError(f"No rows generated for {path}")
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

summary_rows, scene_rows, feature_rows = [], [], []
cell_acc = defaultdict(lambda: {
    "weight": 0.0, "base": 0.0, "delta": 0.0, "values": [],
    "cool": 0, "n": 0, "lon": None, "lat": None, "block": None
})

for scenario_id, scenario_name, ndvi_add, ndbi_add, treated_fraction in scenarios:
    scenario_X = eval_X.copy()
    if scenario_id == "baseline":
        treated = np.zeros(len(eval_X), dtype=bool)
    elif treated_fraction < 1:
        treated = hot_mask.copy()
    else:
        treated = np.ones(len(eval_X), dtype=bool)

    original_ndvi = scenario_X[:, ndvi_idx].copy()
    original_ndbi = scenario_X[:, ndbi_idx].copy()

    new_ndvi = np.clip(original_ndvi + ndvi_add, ndvi_low, ndvi_high)
    new_ndbi = np.clip(original_ndbi + ndbi_add, ndbi_low, ndbi_high)
    scenario_X[treated, ndvi_idx] = new_ndvi[treated]
    scenario_X[treated, ndbi_idx] = new_ndbi[treated]

    feature_rows.append({
        "scenario_id": scenario_id,
        "scenario_name": scenario_name,
        "requested_ndvi_change": ndvi_add,
        "mean_actual_ndvi_change": wmean(scenario_X[:, ndvi_idx] - original_ndvi, eval_weights),
        "requested_ndbi_change": ndbi_add,
        "mean_actual_ndbi_change": wmean(scenario_X[:, ndbi_idx] - original_ndbi, eval_weights),
        "treated_record_fraction": float(np.mean(treated)) if scenario_id != "baseline" else 0.0,
        "ndvi_cap_5th": float(ndvi_low),
        "ndvi_cap_95th": float(ndvi_high),
        "ndbi_cap_5th": float(ndbi_low),
        "ndbi_cap_95th": float(ndbi_high),
    })

    for model_name, model in models.items():
        base_pred = baseline[model_name]
        scenario_pred = base_pred if scenario_id == "baseline" else model.predict(scenario_X)
        delta = scenario_pred - base_pred

        periods = [
            ("2024 validation", eval_year == 2024),
            ("2025 independent test", eval_year == 2025),
            ("2024-2025 combined", np.ones(len(eval_year), dtype=bool)),
        ]
        for period_name, m in periods:
            d, w, tr = delta[m], eval_weights[m], treated[m]
            ci_low, ci_high = bootstrap_scene_ci(
                d, eval_scene[m], w,
                seed=42 + len(summary_rows)
            )
            summary_rows.append({
                "scenario_id": scenario_id,
                "scenario_name": scenario_name,
                "model": model_name,
                "evaluation_period": period_name,
                "records": int(np.sum(m)),
                "scenes": int(len(np.unique(eval_scene[m]))),
                "treated_fraction": float(np.mean(tr)),
                "baseline_predicted_lst_c": wmean(base_pred[m], w),
                "scenario_predicted_lst_c": wmean(scenario_pred[m], w),
                "mean_delta_c": wmean(d, w),
                "cooling_magnitude_c": -wmean(d, w),
                "mean_delta_treated_cells_c": wmean(d[tr], w[tr]) if np.any(tr) else 0.0,
                "median_delta_c": float(np.median(d)),
                "p10_delta_c": float(np.quantile(d, 0.10)),
                "p90_delta_c": float(np.quantile(d, 0.90)),
                "minimum_delta_c": float(np.min(d)),
                "maximum_delta_c": float(np.max(d)),
                "proportion_records_cooling": float(np.mean(d < 0)),
                "scene_bootstrap_ci_low_c": ci_low,
                "scene_bootstrap_ci_high_c": ci_high,
            })

        for scene_id in np.unique(eval_scene):
            m = eval_scene == scene_id
            d, w, tr = delta[m], eval_weights[m], treated[m]
            scene_rows.append({
                "scenario_id": scenario_id,
                "scenario_name": scenario_name,
                "model": model_name,
                "analysis_year": int(eval_year[m][0]),
                "landsat_scene_id": scene_id,
                "landsat_date": eval_date[m][0],
                "records": int(np.sum(m)),
                "treated_fraction": float(np.mean(tr)),
                "baseline_predicted_lst_c": wmean(base_pred[m], w),
                "scenario_predicted_lst_c": wmean(scenario_pred[m], w),
                "mean_delta_c": wmean(d, w),
                "cooling_magnitude_c": -wmean(d, w),
                "mean_delta_treated_cells_c": wmean(d[tr], w[tr]) if np.any(tr) else 0.0,
                "proportion_records_cooling": float(np.mean(d < 0)),
            })

        if model_name == "XGBoost Primary" and scenario_id != "baseline":
            for i in range(len(eval_cell)):
                key = (scenario_id, eval_cell[i])
                a = cell_acc[key]
                w = float(eval_weights[i])
                a["weight"] += w
                a["base"] += w * float(base_pred[i])
                a["delta"] += w * float(delta[i])
                a["values"].append(float(delta[i]))
                a["cool"] += int(delta[i] < 0)
                a["n"] += 1
                a["lon"] = float(eval_lon[i])
                a["lat"] = float(eval_lat[i])
                a["block"] = eval_block[i]

cell_rows = []
for (scenario_id, cell_id), a in cell_acc.items():
    values = np.asarray(a["values"])
    cell_rows.append({
        "scenario_id": scenario_id,
        "cell_id": cell_id,
        "spatial_block_id": a["block"],
        "longitude": a["lon"],
        "latitude": a["lat"],
        "observations_2024_2025": a["n"],
        "mean_baseline_predicted_lst_c": a["base"] / a["weight"],
        "mean_delta_c": a["delta"] / a["weight"],
        "cooling_magnitude_c": -(a["delta"] / a["weight"]),
        "median_delta_c": float(np.median(values)),
        "p10_delta_c": float(np.quantile(values, 0.10)),
        "p90_delta_c": float(np.quantile(values, 0.90)),
        "cooling_frequency": a["cool"] / a["n"],
    })

write_csv(SUMMARY_FILE, summary_rows)
write_csv(SCENE_FILE, scene_rows)
write_csv(CELL_FILE, cell_rows)
write_csv(FEATURE_FILE, feature_rows)

manifest = {
    "stage": "Stage 9 - Adaptation-scenario simulation",
    "created_at": datetime.now().isoformat(timespec="seconds"),
    "simulation_records": int(len(evaluation)),
    "evaluation_scenes": int(len(np.unique(eval_scene))),
    "simulation_period": "2024 and 2025",
    "models": ["XGBoost Primary", "Linear Regression Sensitivity"],
    "feature_bounds": {
        "NDVI": [float(ndvi_low), float(ndvi_high)],
        "NDBI": [float(ndbi_low), float(ndbi_high)],
    },
    "bootstrap_repetitions": 2000,
    "limitations": [
        "Counterfactual model responses, not measured causal effects.",
        "NDBI is a spectral proxy, not direct cool-roof albedo.",
        "Only NDVI and NDBI are changed; weather remains fixed.",
    ],
}
with open(MANIFEST_FILE, "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=2)

print("Stage 9 simulation completed.")
print(f"Summary rows: {len(summary_rows)}")
print(f"Scene rows: {len(scene_rows)}")
print(f"Cell rows: {len(cell_rows)}")
