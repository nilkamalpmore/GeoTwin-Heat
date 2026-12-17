#!/usr/bin/env python3
"""
GeoTwin-Heat — Experiment 6: uncertainty components, reported separately
(Protocol v1.6, Experiment 6; design note v2, confirmed 16 Dec 2026, with the
addendum in DEVIATIONS_AND_DECISIONS_LOG.md entry #15). Addresses R2 Major 9.

This is a transparent set of uncertainty and sensitivity components. It does not
quantify all uncertainty, and no component is pooled with another.

Targets
  T1  scenario cooling (Table 9 definition: scene_balanced_weight mean of baseline -
      perturbed prediction), seven scenarios x {XGBoost, linear}, reported pooled
      2024-2025 (the Table 9 set), 2024 and 2025. Pooled and 2024 values are a
      CONDITIONAL model response on fixed records (2024 is a training year); 2025 is
      held out, but cooling is still a model response, not an observed cooling.
  T2  2025 pixel MAE and scene-macro MAE, models fitted on 2021-2024 (held out).

Order of work
  R1  reproduce Table 9 (12 uniform coolings + XGBoost hotspot, +-0.0015) with the
      saved Stage 8 XGBoost and Table 7 2025 MAE (linear 2.377, XGBoost 2.653); stop.
  R2  refit XGBoost once on all 2021-2024 data (Table B1, seed 42) and compare with
      the saved model; reported separately. A difference > 0.0015 C in any T1/T2
      target is material and stops the run before (ii)/(ii-b) for investigation,
      unless --proceed-after-refit-investigation is given (after the investigation is
      logged).
  (i)   between-scene: scenes drawn uniformly with replacement (as many as in the
        period), 20,000 resamples, seed 42 per period; cooling = sum(w*d)/sum(w) over
        drawn scenes; pixel MAE = sum|e|/N over drawn scenes; scene-macro MAE = mean of
        drawn scenes' MAE. Approximate (scenes are not independent).
  (ii)  model fit: 1,000 draws (seed 42) of the 25 training scenes (2021-2024) with
        replacement; rows physically duplicated in canonical order (multiset sorted by
        scene ID, each scene's rows in file order), original weights kept; the SAME draws for both models; Table B1
        XGBoost (seed 42) and weighted linear regression. Evaluation records, bounds
        and hotspot mask fixed. Status per draw ("ok", "failed", "rank_deficient");
        none dropped. Interval = 2.5/97.5 percentiles of successful draws; endpoint
        Monte Carlo SE = SD of the percentile over 2,000 bootstrap resamples of the
        successful values (seed 43) - numerical, not scientific, uncertainty. If more
        than 1% of draws are not "ok" for a model, its intervals are withheld
        (implementation choice, not registered).
  (ii-b) year-blocked: four years drawn independently with replacement, 1,000 draws
        (seed 42; multinomial probabilities preserved); fits cached per combination;
        limited sensitivity check, no interval interpreted. Leave-one-year-out:
        descriptive.
  (iii) XGBoost - linear: point value; paired scene bootstrap (same draws for both);
        spread over the refit draws in which both models succeeded (count reported).
  (iv)  requested changes 0.025, 0.05, 0.075, 0.10 for greening, NDBI reduction and
        combined, uniform treatment; model-response levels, not calibrated
        interventions.
  (v)   matching rules: Experiment 3 (accuracy only); effect on cooling not quantified.
Exit codes: 0 complete; 2 stopped.
"""
import argparse
import hashlib
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

PRIMARY = ["NDVI", "NDBI", "era5_overpass_air_temp_c", "era5_overpass_rh_pct", "era5_overpass_wind_m_s",
           "era5_overpass_solar_w_m2", "era5_48h_precip_mm", "day_of_year"]
ID_COLS = ["dataset_split", "analysis_year", "cell_id", "landsat_scene_id", "spatial_block_id",
           "scene_balanced_weight", "LST_C"]
REFERENCE_DATA_SHA256 = "f5c5fab5b333bcd1dc11bd944ea1d58c1a9ff1491d59eef106756eadb6f73ff7"
PROTOCOL_SHA256 = "b799e4d03d71fcc437c0ee47195f121cfa28b0cd65b4d96ffcbcb5494b483734"
IDENTITY = {"records": 105251, "cells": 3435, "blocks": 88, "scenes": 33,
            "split_records": {"train": 47627, "validation": 31518, "test": 26106},
            "split_scenes": {"train": 15, "validation": 10, "test": 8}}
SPLIT_YEARS = {"train": {2021, 2022, 2023}, "validation": {2024}, "test": {2025}}
SCENARIOS = [("greening_moderate", 0.05, 0.00, False), ("greening_strong", 0.10, 0.00, False),
             ("ndbi_reduction_moderate", 0.00, -0.05, False), ("ndbi_reduction_strong", 0.00, -0.10, False),
             ("combined_moderate", 0.05, -0.05, False), ("combined_strong", 0.10, -0.10, False),
             ("hotspot_targeted_moderate", 0.05, -0.05, True)]
REPRO = {("xgboost", "greening_moderate"): 0.241, ("linear", "greening_moderate"): 0.060,
         ("xgboost", "greening_strong"): 0.460, ("linear", "greening_strong"): 0.118,
         ("xgboost", "ndbi_reduction_moderate"): 0.871, ("linear", "ndbi_reduction_moderate"): 0.748,
         ("xgboost", "ndbi_reduction_strong"): 1.719, ("linear", "ndbi_reduction_strong"): 1.470,
         ("xgboost", "combined_moderate"): 0.985, ("linear", "combined_moderate"): 0.808,
         ("xgboost", "combined_strong"): 1.715, ("linear", "combined_strong"): 1.588,
         ("xgboost", "hotspot_targeted_moderate"): 0.386}
REPRO_MAE = {"linear": 2.377, "xgboost": 2.653}
TOL = 0.0015
MAGNITUDES = [0.025, 0.05, 0.075, 0.10]
KINDS = {"greening": (1, 0), "ndbi_reduction": (0, -1), "combined": (1, -1)}
PERIODS = ["pooled_2024_2025", "2024", "2025"]
MODELS = ["xgboost", "linear"]
OUTPUTS = ["exp6_verification.json", "exp6_targets_reference.csv", "exp6_between_scene.csv",
           "exp6_model_fit_draws.csv", "exp6_model_fit_summary.csv", "exp6_year_draws.csv",
           "exp6_year_summary.csv", "exp6_loyo.csv", "exp6_model_family.csv", "exp6_magnitude.csv"]
NOT_QUANTIFIED = [
    "LST retrieval error",
    "intervention realisability (scenarios are spectral sensitivity tests, not interventions)",
    "hyperparameter tuning and model selection (hyperparameters and the two model families are fixed)",
    "matching-rule effects on cooling (Experiment 3 covers accuracy only)",
    "spatial support (Experiment 9 is an accuracy sensitivity analysis, not a cooling-uncertainty component)",
    "temporal dependence among scenes (all intervals are approximate)"]


def sha256(path):
    if not path:
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def make_xgb(fast):
    from xgboost import XGBRegressor
    if fast:   # tests only
        return XGBRegressor(n_estimators=20, max_depth=3, learning_rate=0.1, subsample=0.9, colsample_bytree=0.9,
                            reg_lambda=1.0, objective="reg:squarederror", tree_method="hist", n_jobs=1, random_state=42)
    return XGBRegressor(n_estimators=120, max_depth=6, learning_rate=0.05, subsample=0.9, colsample_bytree=0.9,
                        reg_lambda=1.0, objective="reg:squarederror", tree_method="hist", n_jobs=4, random_state=42)


def direction_safe(x, a, lo, hi):
    if a > 0:
        return x + np.minimum(a, np.maximum(hi - x, 0.0))
    if a < 0:
        return x - np.minimum(-a, np.maximum(x - lo, 0.0))
    return x.copy()


def perturb(EX, treated, a_n, a_b, ni, bi, bounds):
    (nlo, nhi), (blo, bhi) = bounds
    Z = EX.copy()
    Z[:, ni] = np.where(treated, direction_safe(EX[:, ni], a_n, nlo, nhi), EX[:, ni])
    Z[:, bi] = np.where(treated, direction_safe(EX[:, bi], a_b, blo, bhi), EX[:, bi])
    return Z


def validate(df, allow):
    obs = {"records": int(len(df)), "cells": int(df["cell_id"].nunique()),
           "blocks": int(df["spatial_block_id"].nunique()), "scenes": int(df["landsat_scene_id"].nunique()),
           "split_records": {k: int(v) for k, v in df["dataset_split"].value_counts().items()},
           "split_scenes": {k: int(v) for k, v in df.groupby("dataset_split")["landsat_scene_id"].nunique().items()}}
    num = df[PRIMARY + ["LST_C", "scene_balanced_weight"]].to_numpy(float)
    yr_ok = all(set(df.loc[df["dataset_split"] == s, "analysis_year"].unique()) <= ys for s, ys in SPLIT_YEARS.items())
    rep = {"identity_observed": obs, "identity_matches_reference": all(obs[k] == IDENTITY[k] for k in IDENTITY),
           "year_split_consistent": bool(yr_ok),
           "duplicate_cell_scene_pairs": int(df.duplicated(["cell_id", "landsat_scene_id"]).sum()),
           "nonfinite_values": int((~np.isfinite(num)).sum()),
           "nonpositive_weights": int((df["scene_balanced_weight"] <= 0).sum())}
    ok = (yr_ok and rep["duplicate_cell_scene_pairs"] == 0 and rep["nonfinite_values"] == 0
          and rep["nonpositive_weights"] == 0 and (rep["identity_matches_reference"] or allow))
    return rep, ok


class Evaluator:
    """Fixed evaluation records, bounds and hotspot mask; computes every T1/T2 target for a pair of models."""

    def __init__(self, df, X, bounds, hot):
        ev = df["analysis_year"].isin([2024, 2025]).to_numpy()
        self.E = df.loc[ev].reset_index(drop=True)
        self.EX = X[ev]
        self.w = self.E["scene_balanced_weight"].to_numpy(float)
        self.y = self.E["LST_C"].to_numpy(float)
        self.scene = self.E["landsat_scene_id"].to_numpy(object)
        yr = self.E["analysis_year"].to_numpy(int)
        self.pmask = {"pooled_2024_2025": np.ones(len(self.E), bool), "2024": yr == 2024, "2025": yr == 2025}
        ni, bi = PRIMARY.index("NDVI"), PRIMARY.index("NDBI")
        self.Z = {sid: perturb(self.EX, hot if hs else np.ones(len(self.E), bool), a_n, a_b, ni, bi, bounds)
                  for sid, a_n, a_b, hs in SCENARIOS}

    def record_values(self, model):
        """Per-record cooling for each scenario, and per-record absolute error (2025)."""
        base = model.predict(self.EX)
        cool = {sid: base - model.predict(self.Z[sid]) for sid, *_ in SCENARIOS}
        return base, cool, np.abs(base - self.y)

    def targets(self, model):
        base, cool, err = self.record_values(model)
        t = {}
        for sid, *_ in SCENARIOS:
            for p in PERIODS:
                m = self.pmask[p]
                t[(f"cooling:{sid}", p)] = float(np.sum(self.w[m] * cool[sid][m]) / np.sum(self.w[m]))
        m = self.pmask["2025"]
        t[("mae_pixel", "2025")] = float(err[m].mean())
        t[("mae_scene_macro", "2025")] = float(pd.Series(err[m]).groupby(self.scene[m]).mean().mean())
        return t


def interpretation(target, period):
    if period != "2025":
        return "conditional model response on fixed records"
    return "held-out accuracy" if target.startswith("mae") else "held-out records (model response)"


def scene_boot(values, w, scene, n_boot, kind):
    """(i): scenes drawn uniformly (seed 42); kind 'ratio' (cooling, sum(w v)/sum(w)), 'pixel' or 'macro' (MAE)."""
    u, inv = np.unique(scene, return_inverse=True)
    idx = np.random.default_rng(42).integers(0, len(u), size=(n_boot, len(u)))
    if kind == "ratio":
        S, W = np.bincount(inv, weights=w * values), np.bincount(inv, weights=w)
        st = S[idx].sum(1) / W[idx].sum(1)
    elif kind == "pixel":
        S, N = np.bincount(inv, weights=values), np.bincount(inv)
        st = S[idx].sum(1) / N[idx].sum(1)
    else:
        st = (np.bincount(inv, weights=values) / np.bincount(inv))[idx].mean(1)
    return float(np.percentile(st, 2.5)), float(np.percentile(st, 97.5)), len(u)


def training_rows(draw, scenes, scene_rows):
    """Canonical, deterministic training rows for one scene draw: the drawn multiset sorted by scene ID
    (scenes are sorted), a scene drawn k times contributing k adjacent copies, each scene's rows in file
    order. Permutations of the same multiset give identical arrays (consistent with the year caching)."""
    return np.concatenate([scene_rows[scenes[j]] for j in np.sort(np.asarray(draw))])


def summarise(vals, n_mcse):
    rb = np.random.default_rng(43).integers(0, len(vals), size=(n_mcse, len(vals)))
    lo = [np.percentile(vals[r], 2.5) for r in rb]
    hi = [np.percentile(vals[r], 97.5) for r in rb]
    return {"mean": float(vals.mean()), "sd": float(vals.std(ddof=1)) if len(vals) > 1 else float("nan"),
            "ci_low": float(np.percentile(vals, 2.5)), "ci_high": float(np.percentile(vals, 97.5)),
            "mcse_ci_low": float(np.std(lo, ddof=1)), "mcse_ci_high": float(np.std(hi, ddof=1))}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True)
    ap.add_argument("--bundle", default=None, help="saved Stage 8 model bundle (required outside test mode)")
    ap.add_argument("--protocol", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--proceed-after-refit-investigation", action="store_true",
                    help="continue after a material refit discrepancy, once the investigation is logged")
    ap.add_argument("--allow-nonreference-data", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--test-mode", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--n-refits", type=int, default=1000, help=argparse.SUPPRESS)
    ap.add_argument("--n-year-draws", type=int, default=1000, help=argparse.SUPPRESS)
    ap.add_argument("--n-boot", type=int, default=20000, help=argparse.SUPPRESS)
    ap.add_argument("--n-mcse", type=int, default=2000, help=argparse.SUPPRESS)
    ap.add_argument("--test-fail-xgb-draw", type=int, default=None, help=argparse.SUPPRESS)
    ap.add_argument("--test-rank-deficient-draw", type=int, default=None, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    out = Path(a.out)
    if out.exists() and any(out.iterdir()):
        print(f"STOP: output directory {out} is not empty; use a new directory.")
        return 2
    out.mkdir(parents=True, exist_ok=True)
    import sklearn
    import xgboost
    from sklearn.linear_model import LinearRegression
    ver = {"experiment": "6 - uncertainty components (design note v2; log #14, #15)", "protocol_version": "v1.6",
           "scope": "a transparent set of uncertainty and sensitivity components; not a quantification of all "
                    "uncertainty; no component is pooled with another",
           "provenance": {"data_sha256": sha256(a.data), "bundle_sha256": sha256(a.bundle),
                          "protocol_sha256": sha256(a.protocol), "script_sha256": sha256(__file__),
                          "python": platform.python_version(), "platform": platform.platform(),
                          "numpy": np.__version__, "pandas": pd.__version__, "scikit_learn": sklearn.__version__,
                          "xgboost": xgboost.__version__},
           "not_quantified": NOT_QUANTIFIED,
           "matching_rules": "Experiment 3 (Table 14) gives matching-rule sensitivity of accuracy only; its effect "
                             "on scenario cooling was not computed and is not quantified."}

    def finish(msg, code):
        ver["status"] = msg
        (out / "exp6_verification.json").write_text(json.dumps(ver, indent=2, default=str))
        print(("STOP: " if code else "") + msg)
        return code

    test = a.test_mode and a.allow_nonreference_data
    nondefault = (a.n_refits != 1000 or a.n_year_draws != 1000 or a.n_boot != 20000 or a.n_mcse != 2000
                  or a.test_fail_xgb_draw is not None or a.test_rank_deficient_draw is not None or a.test_mode)
    if nondefault and not test:
        return finish("test hooks, test mode and reduced counts are for tests only", 2)
    if ver["provenance"]["protocol_sha256"] != PROTOCOL_SHA256:
        return finish("protocol file SHA-256 does not match PROTOCOL_v1.6.md", 2)
    if ver["provenance"]["data_sha256"] != REFERENCE_DATA_SHA256 and not a.allow_nonreference_data:
        return finish("--data SHA-256 does not match the reference Stage 7 file", 2)
    if not a.bundle and not test:
        return finish("--bundle (the saved Stage 8 model) is required", 2)

    df = pd.read_csv(a.data, encoding="utf-8-sig", usecols=lambda c: c in set(ID_COLS + PRIMARY),
                     dtype={"cell_id": str, "landsat_scene_id": str})
    miss = [c for c in ID_COLS + PRIMARY if c not in df.columns]
    if miss:
        return finish(f"missing columns {miss}", 2)
    rep, ok = validate(df, a.allow_nonreference_data)
    ver["validation"] = rep
    if not ok:
        return finish("input failed validation", 2)
    print("Validation: PASS")

    X = df[PRIMARY].to_numpy(float)
    y = df["LST_C"].to_numpy(float)
    wall = df["scene_balanced_weight"].to_numpy(float)
    fit = df["analysis_year"].between(2021, 2024).to_numpy()
    fit_idx = np.flatnonzero(fit)
    ni, bi = PRIMARY.index("NDVI"), PRIMARY.index("NDBI")
    bounds = (tuple(np.quantile(X[fit, ni], [0.05, 0.95])), tuple(np.quantile(X[fit, bi], [0.05, 0.95])))
    ver["bounds"] = {"NDVI": list(map(float, bounds[0])), "NDBI": list(map(float, bounds[1]))}

    def fit_pair(rows, draw_id=None):
        """Fit both models on the given row order; returns (models dict, status dict)."""
        Xf, yf, wf = X[rows], y[rows], wall[rows]
        st, ms = {}, {}
        design = np.column_stack([np.ones(len(rows)), Xf]) * np.sqrt(wf)[:, None]
        forced = draw_id is not None and a.test_rank_deficient_draw is not None and draw_id == a.test_rank_deficient_draw
        if np.linalg.matrix_rank(design) < design.shape[1] or forced:
            st["linear"] = "rank_deficient"
        else:
            ms["linear"] = LinearRegression().fit(Xf, yf, sample_weight=wf)
            st["linear"] = "ok"
        try:
            if draw_id is not None and a.test_fail_xgb_draw is not None and draw_id == a.test_fail_xgb_draw:
                raise RuntimeError("test hook: forced XGBoost failure")
            ms["xgboost"] = make_xgb(test).fit(Xf, yf, sample_weight=wf)
            st["xgboost"] = "ok"
        except Exception as e:   # recorded, never silently dropped
            st["xgboost"] = "failed"
            ver.setdefault("fit_errors", []).append({"draw": draw_id, "error": str(e)[:200]})
        return ms, st

    # ---- saved / reference models -------------------------------------------------
    lin_ref = LinearRegression().fit(X[fit], y[fit], sample_weight=wall[fit])
    if a.bundle:
        import joblib
        bundle = joblib.load(a.bundle)
        key = "model_fit_2021_2024_for_2025_test"
        if key not in bundle or list(bundle.get("features", PRIMARY)) != PRIMARY:
            return finish("bundle lacks the 2021-2024 model or has different features", 2)
        xgb_saved, src = bundle[key], "saved Stage 8 bundle"
    else:
        xgb_saved, src = make_xgb(test).fit(X[fit], y[fit], sample_weight=wall[fit]), "full-data refit (test mode, no bundle)"
    ver["model_source"] = {"xgboost": src, "linear": "weighted refit on 2021-2024 (deterministic)"}
    ev = df["analysis_year"].isin([2024, 2025]).to_numpy()
    scene_ev = df.loc[ev, "landsat_scene_id"].to_numpy(object)
    base_saved = xgb_saved.predict(X[ev])
    hot = np.zeros(ev.sum(), bool)
    for s in np.unique(scene_ev):          # Stage 9 mask from the saved model's baseline; fixed throughout
        k = scene_ev == s
        hot[k] = base_saved[k] >= np.quantile(base_saved[k], 0.80)
    EV = Evaluator(df, X, bounds, hot)
    ref = {"xgboost": EV.targets(xgb_saved), "linear": EV.targets(lin_ref)}

    # ---- R1 reproduction ------------------------------------------------------------
    repro = []
    for (m, sid), pub in REPRO.items():
        got = ref[m][(f"cooling:{sid}", "pooled_2024_2025")]
        repro.append({"item": f"Table 9 {m} / {sid}", "reproduced": round(got, 4), "published": pub,
                      "pass": abs(got - pub) <= TOL})
    for m, pub in REPRO_MAE.items():
        got = ref[m][("mae_pixel", "2025")]
        repro.append({"item": f"Table 7 {m} 2025 MAE", "reproduced": round(got, 4), "published": pub,
                      "pass": abs(got - pub) <= TOL})
    ver["reproduction"] = repro
    for r in repro:
        print(f"  {'PASS' if r['pass'] else 'FAIL'}  {r['item']}: {r['reproduced']} (published {r['published']})")
    if not all(r["pass"] for r in repro) and not a.allow_nonreference_data:
        return finish("reproduction failed; no Experiment 6 component was computed", 2)

    rows = [{"model": m, "target": t, "period": p, "value": v, "interpretation": interpretation(t, p)}
            for m in MODELS for (t, p), v in ref[m].items()]
    pd.DataFrame(rows).to_csv(out / "exp6_targets_reference.csv", index=False)

    # ---- R2 reference-fit check -------------------------------------------------------
    if a.bundle:
        xgb_full = make_xgb(test).fit(X[fit], y[fit], sample_weight=wall[fit])
        dpred = np.abs(xgb_full.predict(X[ev]) - base_saved)
        tfull = EV.targets(xgb_full)
        diffs = {f"{t}|{p}": tfull[(t, p)] - ref["xgboost"][(t, p)] for (t, p) in tfull}
        material = bool(max(abs(v) for v in diffs.values()) > TOL)
        ver["reference_fit_check"] = {
            "status": "compared", "max_abs_prediction_difference": float(dpred.max()),
            "mean_abs_prediction_difference": float(dpred.mean()), "target_differences": diffs,
            "material": material, "materiality_threshold_c": TOL,
            "proceeded_after_investigation": bool(material and a.proceed_after_refit_investigation),
            "note": "reported separately from sampling variability; bootstrap refits are centred on refits"}
        print(f"R2 reference-fit check: max |prediction difference| {dpred.max():.2e} C; "
              f"max |target difference| {max(abs(v) for v in diffs.values()):.4f} C; material: {material}")
        if material and not a.proceed_after_refit_investigation:
            return finish("material difference between the full-data refit and the saved model; investigate and "
                          "log it before running the bootstrap (then rerun with --proceed-after-refit-investigation)", 2)
    else:
        ver["reference_fit_check"] = {"status": "not applicable (no bundle; test mode: the saved model is the refit)"}

    # ---- (i) between-scene -------------------------------------------------------------
    t0 = time.perf_counter()
    rec = {m: EV.record_values(mod) for m, mod in (("xgboost", xgb_saved), ("linear", lin_ref))}
    brows, frows = [], []
    for m in MODELS:
        _, cool, err = rec[m]
        for sid, *_ in SCENARIOS:
            for p in PERIODS:
                k = EV.pmask[p]
                lo, hi, n = scene_boot(cool[sid][k], EV.w[k], EV.scene[k], a.n_boot, "ratio")
                brows.append({"model": m, "target": f"cooling:{sid}", "period": p, "point": ref[m][(f"cooling:{sid}", p)],
                              "ci_low": lo, "ci_high": hi, "n_scenes": n, "method": "uniform scene draws; ratio of weighted sums"})
        k = EV.pmask["2025"]
        for tgt, kind in (("mae_pixel", "pixel"), ("mae_scene_macro", "macro")):
            lo, hi, n = scene_boot(err[k], EV.w[k], EV.scene[k], a.n_boot, kind)
            brows.append({"model": m, "target": tgt, "period": "2025", "point": ref[m][(tgt, "2025")], "ci_low": lo,
                          "ci_high": hi, "n_scenes": n,
                          "method": "uniform scene draws; " + ("sum|e|/N" if kind == "pixel" else "mean of drawn scene MAEs")})
    pd.DataFrame(brows).to_csv(out / "exp6_between_scene.csv", index=False)
    # paired model-family differences (same draws: same seed and scene set)
    for sid, *_ in SCENARIOS:
        for p in PERIODS:
            k = EV.pmask[p]
            d = rec["xgboost"][1][sid][k] - rec["linear"][1][sid][k]
            lo, hi, _ = scene_boot(d, EV.w[k], EV.scene[k], a.n_boot, "ratio")
            frows.append({"target": f"cooling:{sid}", "period": p,
                          "point": ref["xgboost"][(f"cooling:{sid}", p)] - ref["linear"][(f"cooling:{sid}", p)],
                          "paired_ci_low": lo, "paired_ci_high": hi})
    k = EV.pmask["2025"]
    for tgt, kind in (("mae_pixel", "pixel"), ("mae_scene_macro", "macro")):
        ex, el = rec["xgboost"][2][k], rec["linear"][2][k]
        u, inv = np.unique(EV.scene[k], return_inverse=True)
        idx = np.random.default_rng(42).integers(0, len(u), size=(a.n_boot, len(u)))
        if kind == "pixel":
            N = np.bincount(inv)
            st = (np.bincount(inv, weights=ex)[idx].sum(1) - np.bincount(inv, weights=el)[idx].sum(1)) / N[idx].sum(1)
        else:
            st = ((np.bincount(inv, weights=ex) - np.bincount(inv, weights=el)) / np.bincount(inv))[idx].mean(1)
        frows.append({"target": tgt, "period": "2025", "point": ref["xgboost"][(tgt, "2025")] - ref["linear"][(tgt, "2025")],
                      "paired_ci_low": float(np.percentile(st, 2.5)), "paired_ci_high": float(np.percentile(st, 97.5))})
    print(f"(i) between-scene and paired intervals done ({time.perf_counter() - t0:.0f} s)", flush=True)

    # ---- (iv) magnitude ------------------------------------------------------------------
    mrows = []
    for kind, (sn, sb) in KINDS.items():
        for mag in MAGNITUDES:
            Z = perturb(EV.EX, np.ones(len(EV.E), bool), sn * mag, sb * mag, ni, bi, bounds)
            dn, db = Z[:, ni] - EV.EX[:, ni], Z[:, bi] - EV.EX[:, bi]
            lim = np.zeros(len(EV.E), bool)
            if sn:
                lim |= np.abs(dn) < mag - 1e-9
            if sb:
                lim |= np.abs(db) < mag - 1e-9
            for m, mod in (("xgboost", xgb_saved), ("linear", lin_ref)):
                c = mod.predict(EV.EX) - mod.predict(Z)
                for p in PERIODS:
                    kk = EV.pmask[p]
                    lo, hi, _ = scene_boot(c[kk], EV.w[kk], EV.scene[kk], a.n_boot, "ratio")
                    mrows.append({"kind": kind, "requested_change": mag, "model": m, "period": p,
                                  "cooling": float(np.sum(EV.w[kk] * c[kk]) / np.sum(EV.w[kk])), "ci_low": lo, "ci_high": hi,
                                  "realised_ndvi_change": float(np.average(dn[kk], weights=EV.w[kk])),
                                  "realised_ndbi_change": float(np.average(db[kk], weights=EV.w[kk])),
                                  "share_limited_by_bounds": float(lim[kk].mean()),
                                  "label": "model-response level, not a calibrated intervention"})
    pd.DataFrame(mrows).to_csv(out / "exp6_magnitude.csv", index=False)

    # ---- (ii) model-fit refits ------------------------------------------------------------
    fit_scene = df["landsat_scene_id"].to_numpy(object)
    tr_scenes = np.unique(fit_scene[fit])
    scene_rows = {s: fit_idx[fit_scene[fit_idx] == s] for s in tr_scenes}   # file order within each scene
    draws = np.random.default_rng(42).integers(0, len(tr_scenes), size=(a.n_refits, len(tr_scenes)))
    drows = []
    t0 = time.perf_counter()
    for di, dr in enumerate(draws):
        order = training_rows(dr, tr_scenes, scene_rows)   # canonical order, physically duplicated rows
        ms, st = fit_pair(order, di)
        label = ";".join(tr_scenes[j] for j in np.sort(dr))
        for m in MODELS:
            vals = EV.targets(ms[m]) if st[m] == "ok" else None
            for (t, p) in ref[m]:
                drows.append({"draw": di, "model": m, "status": st[m], "draw_scenes": label, "target": t, "period": p,
                              "value": vals[(t, p)] if vals else np.nan})
        if (di + 1) % 50 == 0:
            el = time.perf_counter() - t0
            print(f"(ii) {di + 1}/{a.n_refits} refits ({el / 60:.1f} min; about {el / (di + 1) * (a.n_refits - di - 1) / 60:.0f} min left)", flush=True)
    D = pd.DataFrame(drows)
    D.to_csv(out / "exp6_model_fit_draws.csv", index=False)
    srows = []
    rule = "intervals withheld if more than 1% of draws are not 'ok' for a model (implementation choice, not registered)"
    for m in MODELS:
        dm = D[D.model == m]
        n_draws = dm.draw.nunique()
        bad = dm.groupby("draw").status.first()
        n_failed, n_rank = int((bad == "failed").sum()), int((bad == "rank_deficient").sum())
        withheld = (n_failed + n_rank) / n_draws > 0.01
        for (t, p), g in dm.groupby(["target", "period"], sort=False):
            v = g.loc[g.status == "ok", "value"].to_numpy(float)
            s = summarise(v, a.n_mcse) if len(v) > 1 else {}
            if withheld:
                s.update({"ci_low": np.nan, "ci_high": np.nan, "mcse_ci_low": np.nan, "mcse_ci_high": np.nan})
            srows.append({"model": m, "target": t, "period": p, "point_reference": ref[m][(t, p)], "n_draws": n_draws,
                          "n_ok": int(len(v)), "n_failed": n_failed, "n_rank_deficient": n_rank,
                          "interval_withheld": bool(withheld), **s,
                          "mcse_note": "Monte Carlo SE: numerical uncertainty from finite resampling, not scientific uncertainty",
                          "interpretation": interpretation(t, p)})
    pd.DataFrame(srows).to_csv(out / "exp6_model_fit_summary.csv", index=False)
    ver["model_fit"] = {"n_refits": a.n_refits, "training_scenes": int(len(tr_scenes)), "withholding_rule": rule,
                        "row_order": "canonical: drawn multiset sorted by scene ID, k adjacent copies of a scene "
                                     "drawn k times, each scene's rows in file order; the same order for both models",
                        "status_counts": {f"{m}|{st}": int(n) for (m, st), n in D.groupby(["model", "status"]).draw.nunique().items()}}
    # refit-pair spread for (iii): jointly successful draws only
    W = D.pivot_table(index=["draw", "target", "period"], columns="model", values="value", aggfunc="first")
    S = D.groupby(["draw", "model"]).status.first().unstack()
    joint = S.index[(S["xgboost"] == "ok") & (S["linear"] == "ok")]
    W = W[W.index.get_level_values("draw").isin(joint)]
    diff = (W["xgboost"] - W["linear"]).groupby(level=["target", "period"])
    spread = diff.agg(refit_pairs_mean="mean", refit_pairs_p2_5=lambda v: np.percentile(v, 2.5),
                      refit_pairs_p97_5=lambda v: np.percentile(v, 97.5)).reset_index()
    F = pd.DataFrame(frows).merge(spread, on=["target", "period"], how="left")
    n_pairs = int(S.shape[0])
    F["n_pairs"] = n_pairs
    F["n_joint_pairs"] = int(len(joint))
    F["n_failed_pairs"] = n_pairs - int(len(joint))
    F["refit_interval_withheld"] = (n_pairs - len(joint)) / n_pairs > 0.01
    F.loc[F["refit_interval_withheld"], ["refit_pairs_mean", "refit_pairs_p2_5", "refit_pairs_p97_5"]] = np.nan
    F["pair_rule"] = "refit-pair spread withheld if more than 1% of pairs are not jointly successful (implementation choice)"
    F.to_csv(out / "exp6_model_family.csv", index=False)

    # ---- (ii-b) year-blocked and leave-one-year-out ---------------------------------------
    years = [2021, 2022, 2023, 2024]
    year_rows = {yv: fit_idx[df["analysis_year"].to_numpy()[fit_idx] == yv] for yv in years}
    ydraws = np.random.default_rng(42).integers(0, 4, size=(a.n_year_draws, 4)) + 2021
    cache, yrows = {}, []
    for di, dr in enumerate(ydraws):
        key = tuple(sorted(int(v) for v in dr))
        if key not in cache:
            order = np.concatenate([year_rows[yv] for yv in key])
            ms, st = fit_pair(order)
            cache[key] = {m: (st[m], EV.targets(ms[m]) if st[m] == "ok" else None) for m in MODELS}
        for m in MODELS:
            stt, vals = cache[key][m]
            for (t, p) in ref[m]:
                yrows.append({"draw": di, "years": "-".join(map(str, key)), "model": m, "status": stt, "target": t,
                              "period": p, "value": vals[(t, p)] if vals else np.nan})
    Y = pd.DataFrame(yrows)
    Y.to_csv(out / "exp6_year_draws.csv", index=False)
    combos = Y[Y.model == "linear"].groupby("draw").years.first().value_counts()
    ver["year_blocked"] = {"n_draws": a.n_year_draws, "distinct_combinations": int(len(cache)),
                           "fits_computed": int(len(cache)), "combination_frequencies": combos.to_dict(),
                           "label": "limited sensitivity check (four years); no interval is interpreted"}
    ysum = (Y[Y.status == "ok"].groupby(["model", "target", "period"]).value
            .agg(n="size", min="min", p2_5=lambda v: np.percentile(v, 2.5), median="median",
                 p97_5=lambda v: np.percentile(v, 97.5), max="max").reset_index())
    ysum["label"] = "limited sensitivity check; not interpreted as an interval"
    ysum.to_csv(out / "exp6_year_summary.csv", index=False)
    lrows = []
    for left in years:
        order = np.concatenate([year_rows[yv] for yv in years if yv != left])
        ms, st = fit_pair(order)
        for m in MODELS:
            vals = EV.targets(ms[m]) if st[m] == "ok" else None
            for (t, p) in ref[m]:
                lrows.append({"left_out_year": left, "model": m, "status": st[m], "target": t, "period": p,
                              "value": vals[(t, p)] if vals else np.nan, "label": "descriptive"})
    pd.DataFrame(lrows).to_csv(out / "exp6_loyo.csv", index=False)

    # ---- console summary -------------------------------------------------------------------
    SM = pd.DataFrame(srows)
    for m in MODELS:
        for p in PERIODS:
            r = SM[(SM.model == m) & (SM.target == "cooling:combined_moderate") & (SM.period == p)].iloc[0]
            b = pd.DataFrame(brows)
            b = b[(b.model == m) & (b.target == "cooling:combined_moderate") & (b.period == p)].iloc[0]
            print(f"{m:8s} combined_moderate {p:16s}: point {r.point_reference:.3f}; (i) scenes [{b.ci_low:.3f}, "
                  f"{b.ci_high:.3f}]; (ii) refits [{r.ci_low:.3f}, {r.ci_high:.3f}] (MC SE {r.mcse_ci_low:.3f}/"
                  f"{r.mcse_ci_high:.3f}; ok {r.n_ok}/{r.n_draws})")
    print(f"(ii-b) year-blocked: {len(cache)} distinct combinations in {a.n_year_draws} draws (limited check)")
    return finish("complete", 0)


if __name__ == "__main__":
    sys.exit(main())
