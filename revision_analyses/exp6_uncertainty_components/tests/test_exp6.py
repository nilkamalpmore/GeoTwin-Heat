#!/usr/bin/env python3
"""Synthetic tests for exp6_uncertainty_components.py (design note v2). No real data."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

HERE = Path(__file__).resolve().parent.parent
SCRIPT = HERE / "exp6_uncertainty_components.py"
PROTO = HERE / "PROTOCOL_v1.6.md"
PRIMARY = ["NDVI", "NDBI", "era5_overpass_air_temp_c", "era5_overpass_rh_pct", "era5_overpass_wind_m_s",
           "era5_overpass_solar_w_m2", "era5_48h_precip_mm", "day_of_year"]
SPLIT = {2021: "train", 2022: "train", 2023: "train", 2024: "validation", 2025: "test"}
K = {2021: 3, 2022: 6, 2023: 6, 2024: 10, 2025: 8}
results = []


def check(name, cond):
    results.append(bool(cond))
    print(("  PASS  " if cond else "  FAIL  ") + name)


def dataset(seed=1, ncell=40):
    rng = np.random.default_rng(seed)
    cells = [f"C_{1800 + i}_R_14000" for i in range(ncell)]
    rows = []
    for y, k in K.items():
        for s in range(k):
            sid = f"1_LC08_148047_{y}{3 + s // 4:02d}{1 + 7 * (s % 4):02d}"
            wx = rng.normal(0, 1, 5)
            for c in cells:
                if rng.random() < 0.1:
                    continue
                ndvi, ndbi = rng.uniform(0, .7), rng.uniform(-.25, .2)
                lst = 40 - 9 * ndvi + 7 * ndbi - 6 * ndvi * ndbi + 0.8 * wx[0] + rng.normal(0, 1)
                rows.append({"dataset_split": SPLIT[y], "analysis_year": y, "cell_id": c, "landsat_scene_id": sid,
                             "spatial_block_id": "B" + c[-3:], "LST_C": lst, "NDVI": ndvi, "NDBI": ndbi,
                             "era5_overpass_air_temp_c": 31 + wx[0], "era5_overpass_rh_pct": 55 + 5 * wx[1],
                             "era5_overpass_wind_m_s": 2.5 + .3 * wx[2], "era5_overpass_solar_w_m2": 800 + 20 * wx[3],
                             "era5_48h_precip_mm": abs(wx[4]), "day_of_year": 60 + 6 * s})
    d = pd.DataFrame(rows)
    n = d.groupby("landsat_scene_id").size()
    d["scene_balanced_weight"] = d["landsat_scene_id"].map(n.mean() / n)
    return d


def run(tmp, tag, df, extra=(), override=True, bundle=None):
    p = Path(tmp) / f"{tag}.csv"
    df.to_csv(p, index=False)
    out = Path(tmp) / f"{tag}_out"
    cmd = [sys.executable, "-I", str(SCRIPT), "--data", str(p), "--protocol", str(PROTO), "--out", str(out)]
    if bundle:
        cmd += ["--bundle", str(bundle)]
    if override:
        cmd += ["--allow-nonreference-data", "--test-mode", "--n-refits", "30", "--n-year-draws", "40",
                "--n-boot", "400", "--n-mcse", "200"]
    cmd += list(extra)
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr, out


def wmean(v, w):
    return float(np.sum(v * w) / np.sum(w))


def direction_safe(x, a, lo, hi):
    if a > 0:
        return x + np.minimum(a, np.maximum(hi - x, 0.0))
    if a < 0:
        return x - np.minimum(-a, np.maximum(x - lo, 0.0))
    return x.copy()


def main():
    tmp = tempfile.mkdtemp(prefix="gth_e6_")
    print("Experiment 6 uncertainty components")
    df = dataset()
    code, out, o = run(tmp, "ok", df)
    check("completes on valid inputs", code == 0 and "complete" in out)
    V = json.loads((o / "exp6_verification.json").read_text()) if code == 0 else {}
    R = pd.read_csv(o / "exp6_targets_reference.csv") if code == 0 else pd.DataFrame()

    # independent reference values (linear, full 2021-2024 fit)
    F = df[df.analysis_year <= 2024]; E = df[df.analysis_year >= 2024].reset_index(drop=True)
    lin = LinearRegression().fit(F[PRIMARY], F.LST_C, sample_weight=F.scene_balanced_weight)
    lo_n, hi_n = np.quantile(F.NDVI, [.05, .95]); lo_b, hi_b = np.quantile(F.NDBI, [.05, .95])
    Z = E[PRIMARY].copy(); Z["NDVI"] = direction_safe(E.NDVI.to_numpy(), .05, lo_n, hi_n)
    Z["NDBI"] = direction_safe(E.NDBI.to_numpy(), -.05, lo_b, hi_b)
    cool = lin.predict(E[PRIMARY]) - lin.predict(Z)
    w = E.scene_balanced_weight.to_numpy()

    def ref(model, target, period):
        x = R[(R.model == model) & (R.target == target) & (R.period == period)].value
        return float(x.iloc[0]) if len(x) else np.nan
    check("T1 linear combined_moderate cooling, pooled 2024-2025 = independent recomputation",
          abs(ref("linear", "cooling:combined_moderate", "pooled_2024_2025") - wmean(cool, w)) < 1e-9)
    m24 = (E.analysis_year == 2024).to_numpy()
    check("T1 reported separately for 2024 and 2025 (2024 = independent recomputation)",
          abs(ref("linear", "cooling:combined_moderate", "2024") - wmean(cool[m24], w[m24])) < 1e-9
          and np.isfinite(ref("linear", "cooling:combined_moderate", "2025")))
    T = df[df.analysis_year == 2025]
    e = np.abs(lin.predict(T[PRIMARY]) - T.LST_C.to_numpy())
    sm = pd.Series(e).groupby(T.landsat_scene_id.to_numpy()).mean().mean()
    check("T2 linear 2025 pixel MAE and scene-macro MAE = independent recomputation",
          abs(ref("linear", "mae_pixel", "2025") - e.mean()) < 1e-9 and abs(ref("linear", "mae_scene_macro", "2025") - sm) < 1e-9)
    check("targets are labelled conditional (pooled, 2024) or held out (2025)",
          set(R.loc[R.period != "2025", "interpretation"]) == {"conditional model response on fixed records"}
          and set(R.loc[R.period == "2025", "interpretation"]) <= {"held-out records (model response)", "held-out accuracy"})

    # (i) between-scene bootstrap definitions
    B = pd.read_csv(o / "exp6_between_scene.csv") if code == 0 else pd.DataFrame()
    sc = E.landsat_scene_id.to_numpy(); u, inv = np.unique(sc, return_inverse=True)
    S = np.bincount(inv, weights=w * cool); Wt = np.bincount(inv, weights=w)
    idx = np.random.default_rng(42).integers(0, len(u), size=(400, len(u)))
    st = S[idx].sum(1) / Wt[idx].sum(1)
    row = B[(B.model == "linear") & (B.target == "cooling:combined_moderate") & (B.period == "pooled_2024_2025")]
    check("(i) cooling interval = uniform scene draws, ratio of weighted sums (seed 42)",
          len(row) and abs(row.ci_low.iloc[0] - np.percentile(st, 2.5)) < 1e-9 and abs(row.ci_high.iloc[0] - np.percentile(st, 97.5)) < 1e-9)
    tsc = T.landsat_scene_id.to_numpy(); ut, it = np.unique(tsc, return_inverse=True)
    idt = np.random.default_rng(42).integers(0, len(ut), size=(400, len(ut)))
    pix = np.bincount(it, weights=e)[idt].sum(1) / np.bincount(it)[idt].sum(1)
    smac = (np.bincount(it, weights=e) / np.bincount(it))[idt].mean(1)
    rp = B[(B.model == "linear") & (B.target == "mae_pixel")]; rs = B[(B.model == "linear") & (B.target == "mae_scene_macro")]
    check("(i) pixel MAE (sum|e|/N over drawn scenes) and scene-macro MAE (mean of drawn scene MAEs) defined separately",
          len(rp) and len(rs) and abs(rp.ci_low.iloc[0] - np.percentile(pix, 2.5)) < 1e-9
          and abs(rs.ci_high.iloc[0] - np.percentile(smac, 97.5)) < 1e-9)

    # (ii) model-fit refits
    D = pd.read_csv(o / "exp6_model_fit_draws.csv") if code == 0 else pd.DataFrame()
    tr_sc = np.unique(F.landsat_scene_id)
    draws = np.random.default_rng(42).integers(0, len(tr_sc), size=(30, len(tr_sc)))
    rows0 = np.concatenate([np.flatnonzero(F.landsat_scene_id.to_numpy() == tr_sc[j]) for j in np.sort(draws[0])])
    Fd = F.iloc[rows0]
    lin0 = LinearRegression().fit(Fd[PRIMARY], Fd.LST_C, sample_weight=Fd.scene_balanced_weight)
    c0 = wmean(lin0.predict(E[PRIMARY]) - lin0.predict(Z), w)
    got0 = D[(D.draw == 0) & (D.model == "linear") & (D.target == "cooling:combined_moderate") & (D.period == "pooled_2024_2025")].value
    check("(ii) draw 0, linear: rows physically duplicated in canonical order with original weights (independent refit)",
          len(got0) and abs(got0.iloc[0] - c0) < 1e-9)
    dx = D[(D.draw == 0) & (D.model == "xgboost") & (D.target == "cooling:combined_moderate") & (D.period == "pooled_2024_2025")].value
    from xgboost import XGBRegressor
    mk = lambda: XGBRegressor(n_estimators=20, max_depth=3, learning_rate=0.1, subsample=0.9, colsample_bytree=0.9,
                              reg_lambda=1.0, objective="reg:squarederror", tree_method="hist", n_jobs=1, random_state=42)
    xd = mk().fit(Fd[PRIMARY], Fd.LST_C, sample_weight=Fd.scene_balanced_weight)
    cx = wmean(xd.predict(E[PRIMARY]) - xd.predict(Z), w)
    cnt = np.bincount(draws[0], minlength=len(tr_sc)); mult = pd.Series(cnt, index=tr_sc)
    Fu = F[F.landsat_scene_id.map(mult) > 0]
    xw = mk().fit(Fu[PRIMARY], Fu.LST_C, sample_weight=Fu.scene_balanced_weight * Fu.landsat_scene_id.map(mult))
    cw = wmean(xw.predict(E[PRIMARY]) - xw.predict(Z), w)
    check("(ii) draw 0, XGBoost equals the duplicated-rows fit and differs from the multiplied-weights fit",
          len(dx) and abs(dx.iloc[0] - cx) < 1e-6 and abs(cx - cw) > 1e-6)
    sc_lin = D[(D.model == "linear")].groupby("draw").draw_scenes.first(); sc_x = D[(D.model == "xgboost")].groupby("draw").draw_scenes.first()
    check("(ii) identical scene draws for both model families", len(sc_lin) == 30 and (sc_lin == sc_x).all())
    St = pd.read_csv(o / "exp6_model_fit_summary.csv") if code == 0 else pd.DataFrame()
    vals = D[(D.model == "linear") & (D.target == "cooling:combined_moderate") & (D.period == "pooled_2024_2025") & (D.status == "ok")].value.to_numpy()
    rb = np.random.default_rng(43).integers(0, len(vals), size=(200, len(vals)))
    se_lo = float(np.std([np.percentile(vals[r], 2.5) for r in rb], ddof=1))
    rs2 = St[(St.model == "linear") & (St.target == "cooling:combined_moderate") & (St.period == "pooled_2024_2025")]
    check("(ii) interval = percentiles of refit values; endpoint MC SE = SD over bootstrap of refit values (seed 43)",
          len(rs2) and abs(rs2.ci_low.iloc[0] - np.percentile(vals, 2.5)) < 1e-9 and abs(rs2.mcse_ci_low.iloc[0] - se_lo) < 1e-9)
    check("(ii) MC SE labelled numerical, not scientific", len(St) and St.mcse_note.str.contains("numerical").all())

    # failures recorded, never silently dropped; >1% failures withhold the interval
    code, out, o2 = run(tmp, "fail", df, extra=["--test-fail-xgb-draw", "3", "--test-rank-deficient-draw", "5"])
    D2 = pd.read_csv(o2 / "exp6_model_fit_draws.csv") if code == 0 else pd.DataFrame()
    S2 = pd.read_csv(o2 / "exp6_model_fit_summary.csv") if code == 0 else pd.DataFrame()
    check("(ii) a failed XGBoost draw and a rank-deficient linear draw are recorded with their status",
          code == 0 and set(D2.loc[(D2.model == "xgboost") & (D2.draw == 3), "status"]) == {"failed"}
          and set(D2.loc[(D2.model == "linear") & (D2.draw == 5), "status"]) == {"rank_deficient"})
    check("(ii) all 30 draws kept in the per-draw table (none silently dropped)",
          code == 0 and D2.groupby("model").draw.nunique().eq(30).all())
    sys.path.insert(0, str(HERE))
    import importlib; e6 = importlib.import_module("exp6_uncertainty_components")
    fit_scene = F.landsat_scene_id.to_numpy(); fidx = np.arange(len(F))
    srows = {sc_: fidx[fit_scene == sc_] for sc_ in tr_sc}
    rng = np.random.default_rng(5); dr = rng.integers(0, len(tr_sc), len(tr_sc)); dr[1] = dr[0]   # a repeated scene
    perms = [dr, dr[::-1], rng.permutation(dr), rng.permutation(dr)]
    arrs = [e6.training_rows(pm, tr_sc, srows) for pm in perms]
    check("(ii) canonical order: permutations of the same sampled multiset give identical training arrays",
          all(np.array_equal(arrs[0], a_) for a_ in arrs[1:]) and len(arrs[0]) == sum(len(srows[tr_sc[j]]) for j in dr))
    other_ms = dr.copy(); other_ms[-1] = (other_ms[-1] + 1) % len(tr_sc)
    check("(ii) canonical order: a different multiset gives a different training array",
          not np.array_equal(arrs[0], e6.training_rows(other_ms, tr_sc, srows)))
    check("(ii) with 1 of 30 draws failed (> 1%), the interval is withheld and the counts reported",
          code == 0 and S2.loc[S2.model == "xgboost", "ci_low"].isna().all() and (S2.loc[S2.model == "xgboost", "n_failed"] == 1).all())

    # (ii-b) year-blocked; LOYO
    Y = pd.read_csv(o / "exp6_year_draws.csv") if code == 0 else pd.DataFrame()
    yd = np.random.default_rng(42).integers(0, 4, size=(40, 4)) + 2021
    keys = ["-".join(map(str, sorted(r))) for r in yd]
    got_keys = Y[Y.model == "linear"].groupby("draw").years.first().tolist() if len(Y) else []
    check("(ii-b) years drawn independently with replacement (multinomial probabilities preserved)", got_keys == keys)
    check("(ii-b) distinct combinations and fit caching reported",
          V.get("year_blocked", {}).get("distinct_combinations") == len(set(keys))
          and V.get("year_blocked", {}).get("fits_computed") == len(set(keys)))
    L = pd.read_csv(o / "exp6_loyo.csv") if code == 0 else pd.DataFrame()
    F2 = F[F.analysis_year != 2022]
    l2 = LinearRegression().fit(F2[PRIMARY], F2.LST_C, sample_weight=F2.scene_balanced_weight)
    c2 = wmean(l2.predict(E[PRIMARY]) - l2.predict(Z), w)
    g = L[(L.left_out_year == 2022) & (L.model == "linear") & (L.target == "cooling:combined_moderate") & (L.period == "pooled_2024_2025")].value
    check("(ii-b) leave-one-year-out fits (descriptive) = independent refit", len(g) and abs(g.iloc[0] - c2) < 1e-9)
    nsc = {yv: K[yv] for yv in K}
    Y["distinct_scenes"] = Y.years.map(lambda k: sum(nsc[int(v)] for v in set(k.split("-"))))
    flagged = Y[Y.status != "ok"]
    check("(ii-b) linear fits are flagged only where fewer than 7 distinct scenes make the scene-level predictors "
          "unidentifiable (single-year draws); XGBoost and leave-one-year-out never flagged without a test hook",
          len(Y) and (flagged.model == "linear").all() and (flagged.distinct_scenes < 7).all()
          and (Y.loc[(Y.model == "linear") & (Y.distinct_scenes >= 7), "status"] == "ok").all() and (L.status == "ok").all())

    # (iii) model family, paired
    M = pd.read_csv(o / "exp6_model_family.csv") if code == 0 else pd.DataFrame()
    check("(iii) XGBoost - linear reported with a paired scene interval and the refit-pair spread",
          len(M) and {"point", "paired_ci_low", "paired_ci_high", "refit_pairs_p2_5", "refit_pairs_p97_5"} <= set(M.columns))
    M2 = pd.read_csv(o2 / "exp6_model_family.csv") if (o2 / "exp6_model_family.csv").exists() else pd.DataFrame()
    check("(iii) refit comparisons use only jointly successful pairs, and their number is reported",
          len(M) and (M.n_joint_pairs == 30).all() and len(M2) and (M2.n_joint_pairs == 28).all())
    check("(iii) the 1% rule applies to pairs: with 2 of 30 pairs failed, the refit-pair spread is withheld and counts reported",
          len(M2) and (M2.n_failed_pairs == 2).all() and M2.refit_interval_withheld.all()
          and M2.refit_pairs_p2_5.isna().all() and M2.refit_pairs_p97_5.isna().all()
          and len(M) and (~M.refit_interval_withheld).all() and M.refit_pairs_p2_5.notna().all())
    check("(ii) every interval reports its number of successful draws; the 1% rule is labelled an implementation choice",
          len(St) and (St.n_ok == 30).all() and "implementation choice" in V.get("model_fit", {}).get("withholding_rule", ""))
    # (iv) magnitude
    G = pd.read_csv(o / "exp6_magnitude.csv") if code == 0 else pd.DataFrame()
    check("(iv) four magnitudes x three kinds x two models x three periods",
          len(G) == 4 * 3 * 2 * 3 and set(G.requested_change) == {0.025, 0.05, 0.075, 0.10})
    g05 = G[(G.kind == "combined") & (G.requested_change == 0.05) & (G.model == "linear") & (G.period == "pooled_2024_2025")].cooling
    check("(iv) combined at 0.05 equals the reference combined_moderate cooling", len(g05) and abs(g05.iloc[0] - wmean(cool, w)) < 1e-9)
    check("(iv) labelled model-response levels, with realised change and share limited by bounds",
          len(G) and G.label.str.contains("model-response").all() and G.share_limited_by_bounds.between(0, 1).all())
    # reference-fit check
    check("R2 reference-fit check recorded (test mode without a bundle: not applicable)",
          V.get("reference_fit_check", {}).get("status", "").startswith("not applicable"))
    import joblib
    other = mk().set_params(random_state=7).fit(F[PRIMARY], F.LST_C, sample_weight=F.scene_balanced_weight)
    bp = Path(tmp) / "bundle.joblib"; joblib.dump({"model_fit_2021_2024_for_2025_test": other, "features": PRIMARY}, bp)
    code, out, o3 = run(tmp, "bund", df, bundle=bp)
    V3 = json.loads((o3 / "exp6_verification.json").read_text()) if (o3 / "exp6_verification.json").exists() else {}
    rf = V3.get("reference_fit_check", {})
    check("R2: a material refit discrepancy stops the run before any bootstrap (for investigation)",
          code == 2 and rf.get("material") is True and "investigat" in out
          and not (o3 / "exp6_model_fit_draws.csv").exists() and not (o3 / "exp6_year_draws.csv").exists())
    check("R2: the difference is reported separately (predictions and every target)",
          rf.get("max_abs_prediction_difference", 0) > 0 and "cooling:combined_moderate|pooled_2024_2025" in rf.get("target_differences", {}))
    code, out, o3b = run(tmp, "bund2", df, bundle=bp, extra=["--proceed-after-refit-investigation"])
    V3b = json.loads((o3b / "exp6_verification.json").read_text()) if code == 0 else {}
    check("R2: the run continues only with the explicit option, which is recorded",
          code == 0 and V3b.get("reference_fit_check", {}).get("proceeded_after_investigation") is True)
    check("unquantified sources listed (tuning/model selection, retrieval, realisability, matching on cooling, support)",
          all(k in " ".join(V.get("not_quantified", [])) for k in ["tuning", "retrieval", "realisab", "matching", "support"]))

    # guards
    code, out, o4 = run(tmp, "nonref", df, override=False)
    check("outside test mode, refuses non-reference data", code == 2 and "SHA-256" in out)
    p = subprocess.run([sys.executable, "-I", str(SCRIPT), "--data", str(Path(tmp) / "ok.csv"), "--protocol", str(PROTO),
                        "--out", str(Path(tmp) / "hook_out"), "--test-fail-xgb-draw", "1"], capture_output=True, text=True)
    check("test hooks and reduced counts are refused outside test mode", p.returncode == 2 and "test" in p.stdout)
    o5 = Path(tmp) / "full_out"; o5.mkdir(); (o5 / "x").write_text("x")
    code, out, _ = run(tmp, "full", df, extra=[]) if False else (None, None, None)
    r5 = subprocess.run([sys.executable, "-I", str(SCRIPT), "--data", str(Path(tmp) / "ok.csv"), "--protocol", str(PROTO),
                         "--out", str(o5), "--allow-nonreference-data", "--test-mode"], capture_output=True, text=True)
    check("refuses a non-empty output directory", r5.returncode == 2 and "not empty" in r5.stdout)

    k, n = sum(results), len(results)
    print(f"\n{k}/{n} checks passed")
    return 0 if k == n else 1


if __name__ == "__main__":
    sys.exit(main())
