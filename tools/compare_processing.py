"""Compare the pipeline's git-tracked outputs at a git ref with those in the working tree.

Written on 2026-12-20 to measure how far the change of HEASARC processing (assumption M-01: the PPS products made
with SAS 18.0.0 in 2019, tagged `pps-2019`, against those made with SAS 21.0.0 in 2024) moves each result. It reads
only small git-tracked outputs, computes differences and writes them to a JSON file. It changes nothing else and
applies no rule of its own: the outcomes it reports are the ones the frozen comparison stages wrote at each ref.

Usage (from the repository root, after `dvc repro`):
    python tools/compare_processing.py --base pps-2019 --out results/checks/processing-2024/comparison.json

Differences of a lag are given in seconds and in units of the base (2019) error of the same quantity. Bins are numbered
from 1 in the order of the rows of the lag table; their frequency edges are left out of the JSON, because they come from
the frequency grid, not the data, and tools/leak_check.py would count them as output numbers.
"""
import argparse
import csv
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_at(ref, path):
    """Text of `path` at git ref `ref`, or in the working tree if ref is None."""
    if ref is None:
        return (ROOT / path).read_text()
    return subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, check=True, capture_output=True,
                          text=True).stdout


def load_json(ref, path):
    return json.loads(read_at(ref, path))


def load_csv(ref, path):
    lines = [ln for ln in read_at(ref, path).splitlines() if ln and not ln.startswith("#")]
    return list(csv.DictReader(lines))


def git_commit(ref):
    return subprocess.run(["git", "rev-parse", f"{ref}^{{commit}}"], cwd=ROOT, check=True, capture_output=True,
                          text=True).stdout.strip()


def shift(old, new, old_err):
    d = new - old
    return {"base": old, "new": new, "diff": d, "diff_over_base_err": d / old_err if old_err else None}


def bins(ref, path):
    out = []
    for r in load_csv(ref, path):
        out.append({"f_lo_hz": float(r["f_lo_hz"]), "f_hi_hz": float(r["f_hi_hz"]), "f_mean_hz": float(r["f_mean_hz"]),
                    "lag_s": float(r["lag_s"]), "lag_err_s": float(r["lag_err_s"]),
                    "coh_intrinsic": float(r["coh_intrinsic"]) if r["coh_intrinsic"] not in ("", "nan") else None,
                    "reliable": r["reliable"] in ("1", "True", "true")})
    return out


def compare_bins(base, path):
    old, new = bins(base, path), bins(None, path)
    rows, same_grid = [], len(old) == len(new)
    for i, (o, n) in enumerate(zip(old, new)):
        same_grid &= abs(o["f_lo_hz"] - n["f_lo_hz"]) <= 1e-6 * o["f_lo_hz"]
        rows.append({"bin": i + 1, "reliable_base": o["reliable"], "reliable_new": n["reliable"],
                     "lag_base_s": o["lag_s"], "err_base_s": o["lag_err_s"],
                     "lag_new_s": n["lag_s"], "err_new_s": n["lag_err_s"],
                     "diff_s": n["lag_s"] - o["lag_s"],
                     "diff_over_base_err": (n["lag_s"] - o["lag_s"]) / o["lag_err_s"]})
    both = [r for r in rows if r["reliable_base"] and r["reliable_new"]]
    return {"same_frequency_grid": same_grid, "n_bins": [len(old), len(new)],
            "n_reliable": [sum(r["reliable"] for r in old), sum(r["reliable"] for r in new)],
            "reliable_flag_changed": [r["bin"] for r in rows if r["reliable_base"] != r["reliable_new"]],
            "max_abs_diff_over_base_err_reliable_in_both": max((abs(r["diff_over_base_err"]) for r in both),
                                                               default=None),
            "bins": rows}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", default="pps-2019")
    ap.add_argument("--out", default="results/checks/processing-2024/comparison.json")
    a = ap.parse_args()
    B = a.base

    rep = {"what": "How far the change of processing moves each result: outputs at the base ref against the working "
                   "tree. Made by tools/compare_processing.py.",
           "base_ref": B, "base_commit": git_commit(B)}

    # Processing of the inputs, as the filter stage recorded it.
    fo, fn = load_json(B, "reduction/filter/summary.json"), load_json(None, "reduction/filter/summary.json")
    rep["processed_with"] = {"base": sorted({e["processed_with"] for e in fo["exposures"]}),
                             "new": sorted({e["processed_with"] for e in fn["exposures"]})}

    # R3 and the filter totals.
    to, tn = fo["totals"], fn["totals"]
    rep["R3"] = {k: {"base": to[k], "new": tn[k], "diff": tn[k] - to[k]}
                 for k in ("gti_total_ks", "stdgti_total_ks", "gti_total_livetime_corrected_ks", "ppsgti_total_ks")}
    rep["R3"]["included_exposures_same"] = to["included_exposures"] == tn["included_exposures"]
    keys = ("stdgti_total_s", "flaregti_total_s", "gti_total_s", "ppsgti_total_s", "pps_flcutthr",
            "src_counts_pat4_0p3_10keV_in_gti", "bkg_counts_pat4_0p3_10keV_in_gti", "src_offset_from_RA_OBJ_arcsec",
            "src_area_good_frac", "src_rawx", "src_rawy")
    rep["R3"]["per_exposure"] = [
        {"exposure": f'{eo["obsid"]}_{eo["expo"]}', "include": [eo["include"], en["include"]],
         **{k: {"base": eo.get(k), "new": en.get(k)} for k in keys}}
        for eo, en in zip(fo["exposures"], fn["exposures"])]

    # R1.
    lo, ln = load_json(B, "analysis/lags/summary.json"), load_json(None, "analysis/lags/summary.json")
    hf = lambda d, r: d["high_freq_mean_lag"][r]  # noqa: E731
    r1 = {}
    for r in ("7e-4_to_5e-3_Hz", "7e-4_to_1e-2_Hz"):
        r1[f"high_freq_mean_{r}"] = {**shift(hf(lo, r)["weighted_mean_lag_s"], hf(ln, r)["weighted_mean_lag_s"],
                                             hf(lo, r)["error_s"]),
                                     "err": [hf(lo, r)["error_s"], hf(ln, r)["error_s"]],
                                     "n_bins": [hf(lo, r)["n_bins"], hf(ln, r)["n_bins"]]}
    lf = lambda d: d["low_freq_mean_lag"]["1e-4_to_5e-4_Hz"]  # noqa: E731
    r1["low_freq_mean_1e-4_to_5e-4_Hz"] = {**shift(lf(lo)["weighted_mean_lag_s"], lf(ln)["weighted_mean_lag_s"],
                                                   lf(lo)["error_s"]),
                                           "err": [lf(lo)["error_s"], lf(ln)["error_s"]],
                                           "n_bins": [lf(lo)["n_bins"], lf(ln)["n_bins"]]}
    r1["positive_to_negative_crossing_hz"] = [lo["positive_to_negative_crossing_hz"],
                                              ln["positive_to_negative_crossing_hz"]]
    r1["reliable_bins_f_range_hz"] = [lo["reliable_bins_f_range_hz"], ln["reliable_bins_f_range_hz"]]
    r1["most_negative_reliable_bin"] = [lo["most_negative_reliable_bin"], ln["most_negative_reliable_bin"]]
    r1["lag_frequency"] = compare_bins(B, "analysis/lags/lag_frequency.csv")
    rep["R1"] = r1

    # R1 against F09 (the frozen compare stage's own outputs at each ref).
    co, cn = load_json(B, "results/compare/comparison.json"), load_json(None, "results/compare/comparison.json")
    rep["R1_compared"] = {
        "outcome": [co["outcome"], cn["outcome"]], "reasons": [co["reasons"], cn["reasons"]],
        "outcome_original_plan": [co["outcome_original_plan"], cn["outcome_original_plan"]],
        "max_abs_z_F": [co["baseline"]["max_abs_z_F"], cn["baseline"]["max_abs_z_F"]],
        "high_frequency_mean_on_f09_bins": [co["baseline"]["high_frequency_mean"]["ours"],
                                            cn["baseline"]["high_frequency_mean"]["ours"]],
        "sign_change": [co["baseline"]["sign_change"]["status"], cn["baseline"]["sign_change"]["status"]]}

    # R2 and its registered comparison.
    so, sn = load_json(B, "analysis/r2/summary.json"), load_json(None, "analysis/r2/summary.json")
    zo, zn = load_json(B, "results/r2/comparison.json"), load_json(None, "results/r2/comparison.json")
    rep["R2"] = {**shift(so["r2"]["weighted_mean_lag_s"], sn["r2"]["weighted_mean_lag_s"], so["r2"]["error_s"]),
                 "err": [so["r2"]["error_s"], sn["r2"]["error_s"]], "n_bins": [so["r2"]["n_bins"], sn["r2"]["n_bins"]],
                 "identity_check": [so["identity_check"], sn["identity_check"]],
                 "lag_frequency": compare_bins(B, "analysis/r2/lag_frequency.csv")}
    rep["R2_compared"] = {"z_F": [zo["z_F"], zn["z_F"]], "outcome": [zo["outcome"], zn["outcome"]],
                          "own_spread_s": [zo["own_spread_s"], zn["own_spread_s"]],
                          "own_spread_from": [zo["own_spread_from"], zn["own_spread_from"]],
                          "within_own_spread": [zo["within_own_spread"], zn["within_own_spread"]],
                          "difference_m_minus_T_s": [zo["difference_m_minus_T_s"], zn["difference_m_minus_T_s"]]}

    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rep, indent=1) + "\n")
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
