#!/usr/bin/env python3
"""Independent comparison of R1 with Fabian et al. 2009 Fig. 3.

Written from results/compare/PLAN.md (with Amendments 1 and 2).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))

from compare_lib import (  # noqa: E402
    classify_amendment1,
    classify_original,
    combine_digitised,
    dump,
    f09_bin_edges,
    load_digitised,
    rebin_spectrum,
    shift_edges,
    sign_change_frequency,
    weighted_mean_range,
)

F_LO, F_HI = 7.0e-4, 5.0e-3


def load_spectrum(path):
    path = Path(path)
    if path.suffix == ".npz":
        z = np.load(path)
        keys = set(z.files)
        def pick(*names):
            for n in names:
                if n in keys:
                    return z[n]
            raise KeyError(f"none of {names} in {path}: {sorted(keys)}")

        freqs = pick("freqs", "freq", "frequency", "f")
        C = pick("C", "cross", "cross_spectrum", "cs")
        Ps = pick("Ps", "P_soft", "power_soft", "ps")
        Ph = pick("Ph", "P_hard", "power_hard", "ph")
        noise_s = float(np.asarray(pick("noise_soft", "noise_s", "Ns", "n_soft")).reshape(-1)[0])
        noise_h = float(np.asarray(pick("noise_hard", "noise_h", "Nh", "n_hard")).reshape(-1)[0])
        n_seg = int(np.asarray(z["n_seg"]).reshape(-1)[0]) if "n_seg" in keys else 4
        return {
            "freqs": np.asarray(freqs, float),
            "C": np.asarray(C),
            "Ps": np.asarray(Ps, float),
            "Ph": np.asarray(Ph, float),
            "noise_soft": noise_s,
            "noise_hard": noise_h,
            "n_seg": n_seg,
        }
    raise ValueError(path)


def spectrum_from_phase1_segments():
    """Fallback: rebuild the unbinned spectrum with the verifier's own code."""
    raise RuntimeError("provide a spectrum file")


def per_bin_stats(ours_rows, points, f09_key="f09"):
    table = []
    for i, (row, p) in enumerate(zip(ours_rows, points)):
        f09 = p[f09_key] if f09_key == "f09" else None
        if f09_key == "f09":
            T = p["f09"]["lag_s"]
            S = p["f09"]["S"]
            delta = p["f09"]["delta"]
            f_pub = p["f09"]["f_hz"]
        elif f09_key == "ay":
            T = p["ay"]["lag_s"]
            S = 0.5 * (p["ay"]["lag_top_s"] - p["ay"]["lag_bottom_s"])
            delta = p["f09"]["delta"]
            f_pub = p["ay"]["f_hz"]
        elif f09_key == "mean":
            T = p["mean_reading"]["lag_s"]
            S = 0.5 * (p["mean_reading"]["lag_top_s"] - p["mean_reading"]["lag_bottom_s"])
            delta = p["f09"]["delta"]
            f_pub = p["mean_reading"]["f_hz"]
        else:
            raise ValueError(f09_key)
        rec = {
            "point": p["point"],
            "f_f09_hz": f_pub,
            "T_s": T,
            "S_s": S,
            "delta_s": delta,
            "compared": bool(row.get("compared")),
            "reliable": bool(row.get("reliable")),
        }
        if row.get("compared"):
            tau = row["lag_s"]
            sigma = row["lag_err_s"]
            d = tau - T
            z_f = d / math.sqrt(S ** 2 + delta ** 2)
            z_c = d / math.sqrt(sigma ** 2 + S ** 2 + delta ** 2) if sigma and np.isfinite(sigma) else None
            rec.update(
                {
                    "tau_s": tau,
                    "sigma_s": sigma,
                    "d_s": d,
                    "z_F": z_f,
                    "z_C": z_c,
                    "rho": (sigma / S) if (S and sigma and np.isfinite(sigma)) else None,
                    "f_mean_hz": row["f_mean_hz"],
                    "counts": bool(row.get("reliable")),
                }
            )
        table.append(rec)
    return table


def evaluate(spectrum, points, edges, f09_key="f09"):
    rows = rebin_spectrum(
        spectrum["freqs"],
        spectrum["C"],
        spectrum["Ps"],
        spectrum["Ph"],
        edges,
        spectrum["noise_soft"],
        spectrum["noise_hard"],
        spectrum["n_seg"],
    )
    table = per_bin_stats(rows, points, f09_key=f09_key)
    compared = [r for r in table if r.get("compared")]
    counting = [r for r in compared if r.get("counts")]
    z_count = [r["z_F"] for r in counting]
    # sign change on compared bins, using our f_mean and F09 f
    ours_f = [r["f_mean_hz"] for r in compared]
    ours_lag = [r["tau_s"] for r in compared]
    f09_f = [r["f_f09_hz"] for r in compared]
    f09_lag = [r["T_s"] for r in compared]
    fo, io0, io1, no = sign_change_frequency(ours_f, ours_lag)
    ff, if0, if1, nf = sign_change_frequency(f09_f, f09_lag)
    sign_ours = {"f_hz": fo, "i_left": io0, "i_right": io1, "n": no}
    sign_f09 = {"f_hz": ff, "i_left": if0, "i_right": if1, "n": nf}

    # weighted means: bins with frequency in range. Use F09 frequency for both, as the
    # comparison is on F09's bins. Also require our bin compared.
    freqs_for_mean = []
    ours_lags = []
    ours_errs = []
    f09_lags = []
    f09_errs = []
    f09_deltas = []
    for r in compared:
        freqs_for_mean.append(r["f_f09_hz"])
        ours_lags.append(r["tau_s"])
        ours_errs.append(r["sigma_s"] if r["sigma_s"] and r["sigma_s"] > 0 else np.nan)
        f09_lags.append(r["T_s"])
        f09_errs.append(r["S_s"])
        f09_deltas.append(r["delta_s"])
    m_ours = weighted_mean_range(freqs_for_mean, ours_lags, ours_errs, F_LO, F_HI)
    # F09 weights are F09 errors; include compared bins in range (plan: same way for both spectra)
    m_f09 = weighted_mean_range(
        freqs_for_mean, f09_lags, f09_errs, F_LO, F_HI, deltas=f09_deltas
    )
    z_mean = None
    if m_ours and m_f09:
        z_mean = (m_ours["mean_s"] - m_f09["mean_s"]) / math.sqrt(
            m_f09["err_s"] ** 2 + m_f09["delta_m"] ** 2
        )

    opposite = []
    for r in counting:
        if r["tau_s"] * r["T_s"] < 0:
            if abs(r["tau_s"]) > 2 * r["sigma_s"] and abs(r["T_s"]) > 2 * r["S_s"]:
                opposite.append(r["point"])

    rho_vals = [r["rho"] for r in counting if r.get("rho") is not None]
    median_rho = float(np.median(rho_vals)) if rho_vals else None
    z_c_vals = [r["z_C"] for r in counting if r.get("z_C") is not None]
    chi2 = float(np.sum(np.square(z_c_vals))) if z_c_vals else None

    return {
        "rows": rows,
        "table": table,
        "counting_points": [r["point"] for r in counting],
        "z_F_counting": z_count,
        "rms_z_F": float(np.sqrt(np.mean(np.square(z_count)))) if z_count else None,
        "max_abs_z_F": float(np.max(np.abs(z_count))) if z_count else None,
        "sign_ours": sign_ours,
        "sign_f09": sign_f09,
        "m_ours": m_ours,
        "m_f09": m_f09,
        "z_mean": z_mean,
        "opposite_2sig_points": opposite,
        "median_rho": median_rho,
        "error_bars": (
            "similar"
            if median_rho is not None and 0.67 <= median_rho <= 1.5
            else "differ"
        ),
        "chi2_z_C": chi2,
        "n_counting": len(counting),
    }


def variant_spread(baseline_eval, variant_evals):
    """z = (ours - variant) / variant_error, on bins that count for the baseline."""
    base_table = {r["point"]: r for r in baseline_eval["table"] if r.get("compared")}
    spreads = []
    for name, ev in variant_evals:
        zs = []
        var_table = {r["point"]: r for r in ev["table"] if r.get("compared")}
        for pt, br in base_table.items():
            if not br.get("counts"):
                continue
            vr = var_table.get(pt)
            if not vr or not vr.get("compared"):
                continue
            sig = vr["sigma_s"]
            if not sig or not np.isfinite(sig) or sig <= 0:
                continue
            zs.append((br["tau_s"] - vr["tau_s"]) / sig)
        rms = float(np.sqrt(np.mean(np.square(zs)))) if zs else None
        mx = float(np.max(np.abs(zs))) if zs else None
        spreads.append({"variant": name, "rms_z": rms, "max_abs_z": mx, "n": len(zs)})
    rms_limit = max((s["rms_z"] for s in spreads if s["rms_z"] is not None), default=None)
    z_limit = max((s["max_abs_z"] for s in spreads if s["max_abs_z"] is not None), default=None)
    return spreads, rms_limit, z_limit


def main():
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--spectrum", required=True, help="baseline unbinned spectrum npz")
    p.add_argument("--variant", action="append", default=[], help="name=path.npz")
    p.add_argument("--out", required=True)
    args = p.parse_args()

    ay, ai, ay_meta, ai_meta = load_digitised()
    points, unmatched, floor, y_range = combine_digitised(ay, ai, ay_meta, ai_meta)
    edges, gaps = f09_bin_edges(points, source="ai")
    spectrum = load_spectrum(args.spectrum)
    base = evaluate(spectrum, points, edges, f09_key="f09")

    variant_evals = []
    for item in args.variant:
        name, path = item.split("=", 1)
        variant_evals.append((name, evaluate(load_spectrum(path), points, edges, f09_key="f09")))

    spreads, rms_limit, z_limit = variant_spread(base, variant_evals)
    spread_ok = rms_limit is not None and z_limit is not None
    within = False
    if spread_ok and base["rms_z_F"] is not None and base["max_abs_z_F"] is not None:
        within = (base["rms_z_F"] <= rms_limit) and (base["max_abs_z_F"] <= z_limit)

    outcome, reasons = classify_amendment1(
        base["z_mean"],
        base["sign_ours"],
        base["sign_f09"],
        within,
        bool(base["opposite_2sig_points"]),
        spread_ok,
    )
    orig, orig_reasons = classify_original(
        base["z_F_counting"],
        base["sign_ours"],
        base["sign_f09"],
        bool(base["opposite_2sig_points"]),
    )

    # sensitivity: each digitisation on its own, and the mean of both
    sens = {}
    for key, edge_src in [("ay", "ay"), ("ai", "ai"), ("mean", "mean")]:
        e, g = f09_bin_edges(points, source=edge_src if edge_src != "mean" else "mean")
        ev = evaluate(spectrum, points, e, f09_key=key if key != "ai" else "f09")
        # own spread still from baseline variants, judged on this evaluation's z_F
        within_s = False
        if spread_ok and ev["rms_z_F"] is not None:
            within_s = (ev["rms_z_F"] <= rms_limit) and (ev["max_abs_z_F"] <= z_limit)
        oc, rs = classify_amendment1(
            ev["z_mean"], ev["sign_ours"], ev["sign_f09"], within_s, bool(ev["opposite_2sig_points"]), spread_ok
        )
        sens[key] = {"outcome": oc, "reasons": rs, "z_mean": ev["z_mean"], "rms_z_F": ev["rms_z_F"]}

    # A-11 spacing ratio of F09 frequencies
    freqs = np.array([p["f09"]["f_hz"] for p in points])
    ratios = freqs[1:] / freqs[:-1]
    a11 = {
        "ratios": ratios.tolist(),
        "median_ratio": float(np.median(ratios)),
        "mean_ratio": float(np.mean(ratios)),
        "scatter_dex": float(np.std(np.log10(ratios))),
    }

    bins_above = []
    if z_limit is not None:
        bins_above = [
            r["point"]
            for r in base["table"]
            if r.get("counts") and abs(r["z_F"]) > z_limit
        ]

    out = {
        "unmatched": unmatched,
        "agreement": [p["agreement"] | {"point": p["point"]} for p in points],
        "digitisation_floor_s": floor,
        "lag_axis_range_s": y_range,
        "edges_hz": edges.tolist(),
        "edge_gaps": gaps,
        "f09_points": [p["f09"] | {"point": p["point"]} for p in points],
        "baseline": {
            "table": base["table"],
            "counting_points": base["counting_points"],
            "z_mean": base["z_mean"],
            "m_ours": base["m_ours"],
            "m_f09": base["m_f09"],
            "rms_z_F": base["rms_z_F"],
            "max_abs_z_F": base["max_abs_z_F"],
            "sign_ours": base["sign_ours"],
            "sign_f09": base["sign_f09"],
            "opposite_2sig_points": base["opposite_2sig_points"],
            "median_rho": base["median_rho"],
            "error_bars": base["error_bars"],
            "chi2_z_C": base["chi2_z_C"],
        },
        "own_spread": {
            "variants": spreads,
            "rms_limit": rms_limit,
            "z_limit": z_limit,
            "within": within,
        },
        "outcome_amendment1": outcome,
        "outcome_amendment1_reasons": reasons,
        "bins_above_z_limit": bins_above,
        "outcome_original": orig,
        "outcome_original_reasons": orig_reasons,
        "sensitivity": sens,
        "a11_spacing": a11,
    }
    dump(args.out, out)
    print(json.dumps({
        "outcome_amendment1": outcome,
        "reasons": reasons,
        "outcome_original": orig,
        "z_mean": base["z_mean"],
        "rms_z_F": base["rms_z_F"],
        "max_abs_z_F": base["max_abs_z_F"],
        "within_spread": within,
        "m_ours": base["m_ours"],
        "m_f09": base["m_f09"],
    }, indent=2))


if __name__ == "__main__":
    main()
