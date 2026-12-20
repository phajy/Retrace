#!/usr/bin/env python3
"""Run the verifier's R1 and R2 comparisons on the project's baseline inputs."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
from astropy.io import fits

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE / "code"))

import make_spectra as ms  # noqa: E402
import rederive as rd  # noqa: E402

OUT = HERE / "outputs_compare"


def convert_project_spectrum(noise_s, noise_h):
    z = np.load(ROOT / "analysis/lags/output/unbinned_cross_spectrum.npz")
    path = OUT / "spectra" / "project_r1_baseline.npz"
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(
        path,
        freqs=z["freq"],
        C=z["cross"],
        Ps=z["power_soft"],
        Ph=z["power_hard"],
        noise_soft=np.array([noise_s]),
        noise_hard=np.array([noise_h]),
        n_seg=np.array([int(z["n_segments"])]),
    )
    return path


def noise_from_lag_csv():
    with open(ROOT / "analysis/lags/lag_frequency.csv") as f:
        # skip comment lines
        lines = [ln for ln in f if not ln.startswith("#")]
    reader = csv.DictReader(lines)
    row = next(reader)
    return float(row["noise_soft"]), float(row["noise_hard"])


def load_pipeline_lc(exposure):
    path = ROOT / f"analysis/lightcurves/output/{exposure}_lc.fits"
    with fits.open(path) as hdul:
        hdr = hdul[1].header
        d = hdul[1].data
        backrat = float(hdr["BACKRAT"])
        dt = float(hdr["DT"])
    t = np.asarray(d["TIME"], float)
    lc = {
        "t_start": t,  # TIME is bin centre in this file? check
        "dt": dt,
        "src_soft": np.asarray(d["SRC_SOFT"], float),
        "bkg_soft": np.asarray(d["BKG_SOFT"], float),
        "src_hard": np.asarray(d["SRC_HARD"], float),
        "bkg_hard": np.asarray(d["BKG_HARD"], float),
        "fracexp": np.asarray(d["FRACEXP"], float),
        "in_flaregti": np.asarray(d["IN_FLAREGTI"], float),
        "backrat": backrat,
        "n_bins": len(t),
    }
    # Pipeline TIME is the bin centre. Convert to start for window times only.
    lc["t_start"] = t - 0.5 * dt
    lc["t_stop"] = t + 0.5 * dt
    lc["t0"] = float(lc["t_start"][0])
    return lc


def build_variants_from_pipeline_lcs():
    params = rd.load_params()
    exposures = [
        "0511580101_PNS001",
        "0511580201_PNS001",
        "0511580301_PNU002",
        "0511580401_PNU002",
    ]
    lcs = [load_pipeline_lc(e) for e in exposures]
    variants = {
        "win95": {"segment_s": 95000, "placement": "a09"},
        "win90": {"segment_s": 90000, "placement": "a09"},
        "win80": {"segment_s": 80000, "placement": "a09"},
        "win_end": {"segment_s": 100000, "placement": "end"},
    }
    written = {}
    dt = params["lightcurves"]["dt_s"]
    outdir = OUT / "spectra"
    outdir.mkdir(parents=True, exist_ok=True)
    for name, spec in variants.items():
        segs_s, segs_h, ns_list, nh_list, windows = [], [], [], [], []
        for lc in lcs:
            win = ms.choose_window_length(
                lc, spec["segment_s"], params["lags"]["max_gap_fill_s"], spec["placement"]
            )
            s, h, ns, nh = ms.extract_segments_varlen(lc, win, params, True)
            segs_s.append(s)
            segs_h.append(h)
            ns_list.append(ns)
            nh_list.append(nh)
            windows.append(win)
        freqs, C, Ps, Ph, n_seg = ms.unbinned(segs_s, segs_h, dt)
        path = outdir / f"projectlc_{name}.npz"
        ms.save_spectrum(
            path,
            freqs,
            C,
            Ps,
            Ph,
            float(np.mean(ns_list)),
            float(np.mean(nh_list)),
            n_seg,
            {"variant": name, "source": "pipeline light curves", "windows": windows},
        )
        written[name] = path
        print("wrote", path)
    return written


def shifted_edge_variants(baseline_npz, edges_note=True):
    """Edge variants re-bin the same unbinned spectrum; handled in compare_r1 via --spectrum.

    Here we only record that edge variants use the baseline spectrum.
    """
    return baseline_npz


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ns, nh = noise_from_lag_csv()
    print("noise", ns, nh)
    base = convert_project_spectrum(ns, nh)
    variants = build_variants_from_pipeline_lcs()

    # Edge-shift variants: re-bin baseline spectrum on shifted F09 edges.
    # Implemented by a small extra evaluation after the main compare_r1 run.
    cmd_variants = [f"{k}={v}" for k, v in variants.items()]
    import subprocess

    py = sys.executable
    out_json = OUT / "r1_comparison.json"
    args = [
        py,
        str(HERE / "code" / "compare_r1.py"),
        "--spectrum",
        str(base),
        "--out",
        str(out_json),
    ]
    for item in cmd_variants:
        args.extend(["--variant", item])
    # Also pass baseline as a dummy? no
    print("running", args)
    subprocess.check_call(args)

    # Edge variants: evaluate baseline spectrum on shifted edges
    from compare_lib import (
        combine_digitised,
        dump,
        f09_bin_edges,
        load_digitised,
        shift_edges,
    )
    from compare_r1 import evaluate, load_spectrum, variant_spread

    ay, ai, ay_meta, ai_meta = load_digitised()
    points, *_ = combine_digitised(ay, ai, ay_meta, ai_meta)
    edges, _ = f09_bin_edges(points, "ai")
    spectrum = load_spectrum(base)
    base_eval = evaluate(spectrum, points, edges)
    edge_evals = []
    for frac in (-0.10, -0.05, 0.05, 0.10):
        e2 = shift_edges(edges, frac)
        edge_evals.append((f"edges {frac:+.2f}", evaluate(spectrum, points, e2)))
    # merge with window variants already in the json
    with open(out_json) as f:
        result = json.load(f)
    window_spreads = result["own_spread"]["variants"]
    spreads, rms_limit, z_limit = variant_spread(base_eval, edge_evals)
    all_spreads = spreads + window_spreads
    rms_limit = max(s["rms_z"] for s in all_spreads if s["rms_z"] is not None)
    z_limit = max(s["max_abs_z"] for s in all_spreads if s["max_abs_z"] is not None)
    within = (base_eval["rms_z_F"] <= rms_limit) and (base_eval["max_abs_z_F"] <= z_limit)
    from compare_lib import classify_amendment1

    outcome, reasons = classify_amendment1(
        base_eval["z_mean"],
        base_eval["sign_ours"],
        base_eval["sign_f09"],
        within,
        bool(base_eval["opposite_2sig_points"]),
        True,
    )
    result["own_spread"] = {
        "variants": all_spreads,
        "rms_limit": rms_limit,
        "z_limit": z_limit,
        "within": within,
    }
    result["outcome_amendment1"] = outcome
    result["outcome_amendment1_reasons"] = reasons
    result["bins_above_z_limit"] = [
        r["point"]
        for r in base_eval["table"]
        if r.get("counts") and abs(r["z_F"]) > z_limit
    ]
    dump(out_json, result)
    print("R1 outcome", outcome, reasons, "z_mean", base_eval["z_mean"], "within", within)

    # R2 comparison from the project's summary (plan input).
    # The committed summary uses weighted_mean_lag_s / error_s; convert to the
    # format compare_r2.py reads, without changing the committed comparison rule.
    raw = json.load(open(ROOT / "analysis/r2/summary.json"))
    converted = {
        "r2": {
            "mean_s": raw["r2"]["weighted_mean_lag_s"],
            "err_s": raw["r2"]["error_s"],
        },
        "own_spread": raw["own_spread"]["value_s"],
        "f_range_alt": {
            "mean_s": raw["sensitivity"]["f_range_alt"]["weighted_mean_lag_s"],
            "err_s": raw["sensitivity"]["f_range_alt"]["error_s"],
        },
        "all_bins_reliable_or_not": {
            "mean_s": raw["sensitivity"]["all_bins_reliable_or_not"]["weighted_mean_lag_s"],
            "err_s": raw["sensitivity"]["all_bins_reliable_or_not"]["error_s"],
        },
        "one_broad_bin": {
            "mean_s": raw["sensitivity"]["one_broad_bin"]["lag_s"],
            "err_s": raw["sensitivity"]["one_broad_bin"]["lag_err_s"],
        },
        "pattern_max_12": {
            "mean_s": raw["sensitivity"]["pattern_max_12"]["value"]["weighted_mean_lag_s"],
            "err_s": raw["sensitivity"]["pattern_max_12"]["value"]["error_s"],
        },
        "background_subtract_false": {
            "mean_s": raw["sensitivity"]["background_subtract_false"]["value"]["weighted_mean_lag_s"],
            "err_s": raw["sensitivity"]["background_subtract_false"]["value"]["error_s"],
        },
    }
    conv_path = OUT / "r2_summary_converted.json"
    with open(conv_path, "w") as f:
        json.dump(converted, f, indent=2)
        f.write("\n")
    subprocess.check_call(
        [
            py,
            str(HERE / "code" / "compare_r2.py"),
            "--summary",
            str(conv_path),
            "--own-spread",
            str(converted["own_spread"]),
            "--out",
            str(OUT / "r2_comparison.json"),
        ]
    )


if __name__ == "__main__":
    main()
