#!/usr/bin/env python3
"""Compare phase-1 re-derivation outputs with the explainer's committed outputs."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = HERE / "outputs"


def read_lag_csv(path: Path):
    rows = []
    with open(path, newline="") as f:
        # skip comment lines
        lines = [ln for ln in f if not ln.startswith("#")]
    reader = csv.DictReader(lines)
    for r in reader:
        rows.append(r)
    return rows


def fnum(x):
    if x is None or x == "" or str(x).lower() == "nan":
        return None
    return float(x)


def compare_table(mine_rows, theirs_rows, label):
    report = {"label": label, "n_mine": len(mine_rows), "n_theirs": len(theirs_rows), "bins": []}
    same_n = len(mine_rows) == len(theirs_rows)
    same_freq = True
    same_reliable = True
    reliable_fail = []
    for i, (a, b) in enumerate(zip(mine_rows, theirs_rows)):
        fa = {k: fnum(a[k]) for k in ("f_lo_hz", "f_hi_hz", "f_mean_hz", "lag_s", "lag_err_s")}
        fb = {k: fnum(b[k]) for k in ("f_lo_hz", "f_hi_hz", "f_mean_hz", "lag_s", "lag_err_s")}
        rel_a = int(float(a["reliable"]))
        rel_b = int(float(b["reliable"]))
        freq_ok = all(abs(fa[k] - fb[k]) <= 1e-9 for k in ("f_lo_hz", "f_hi_hz", "f_mean_hz"))
        if not freq_ok:
            same_freq = False
        if rel_a != rel_b:
            same_reliable = False
        dlag = None if fa["lag_s"] is None or fb["lag_s"] is None else fa["lag_s"] - fb["lag_s"]
        derr = None if fa["lag_err_s"] is None or fb["lag_err_s"] is None else fa["lag_err_s"] - fb["lag_err_s"]
        thresh = None if fb["lag_err_s"] is None else 0.10 * fb["lag_err_s"]
        reliable_ok = True
        if rel_b == 1 and dlag is not None and thresh is not None:
            reliable_ok = abs(dlag) <= thresh
            if not reliable_ok:
                reliable_fail.append(i)
        report["bins"].append(
            {
                "i": i,
                "f_mean_hz": fb["f_mean_hz"],
                "reliable_mine": rel_a,
                "reliable_theirs": rel_b,
                "lag_mine": fa["lag_s"],
                "lag_theirs": fb["lag_s"],
                "d_lag_s": dlag,
                "err_mine": fa["lag_err_s"],
                "err_theirs": fb["lag_err_s"],
                "d_err_s": derr,
                "abs_d_lag_over_err_theirs": (abs(dlag) / fb["lag_err_s"]) if dlag is not None and fb["lag_err_s"] else None,
                "reliable_lag_within_0p10_err": reliable_ok if rel_b == 1 else None,
                "freq_ok": freq_ok,
            }
        )
    report["same_n"] = same_n
    report["same_freq"] = same_freq
    report["same_reliable"] = same_reliable
    report["reliable_bins_failing_0p10_err"] = reliable_fail
    return report


def main():
    mine = json.loads((OUT / "summary.json").read_text())
    filt = json.loads((ROOT / "reduction/filter/summary.json").read_text())
    lags = json.loads((ROOT / "analysis/lags/summary.json").read_text())
    r2 = json.loads((ROOT / "analysis/r2/summary.json").read_text())
    cmp_mine = json.loads((OUT / "r2_comparison.json").read_text())
    cmp_theirs = json.loads((ROOT / "results/r2/comparison.json").read_text())

    r3_mine = mine["R3"]["gti_total_ks"]
    r3_theirs = filt["totals"]["gti_total_ks"]
    r3 = {
        "mine_ks": r3_mine,
        "theirs_ks": r3_theirs,
        "delta_ks": r3_mine - r3_theirs,
        "matches": abs(r3_mine - r3_theirs) <= 0.010,
    }

    r1_table = compare_table(
        json.loads((OUT / "r1_lag_frequency.json").read_text()),
        # convert csv dicts to same keys; json mine already has lag_s
        [
            {
                "f_lo_hz": r["f_lo_hz"],
                "f_hi_hz": r["f_hi_hz"],
                "f_mean_hz": r["f_mean_hz"],
                "lag_s": r["lag_s"],
                "lag_err_s": r["lag_err_s"],
                "reliable": r["reliable"],
            }
            for r in read_lag_csv(ROOT / "analysis/lags/lag_frequency.csv")
        ],
        "R1",
    )
    # mine json uses lag_s already; compare_table expects dicts with those keys
    r1_table = compare_table(
        [
            {
                "f_lo_hz": r["f_lo_hz"],
                "f_hi_hz": r["f_hi_hz"],
                "f_mean_hz": r["f_mean_hz"],
                "lag_s": r["lag_s"],
                "lag_err_s": r["lag_err_s"],
                "reliable": r["reliable"],
            }
            for r in json.loads((OUT / "r1_lag_frequency.json").read_text())
        ],
        [
            {
                "f_lo_hz": r["f_lo_hz"],
                "f_hi_hz": r["f_hi_hz"],
                "f_mean_hz": r["f_mean_hz"],
                "lag_s": r["lag_s"],
                "lag_err_s": r["lag_err_s"],
                "reliable": r["reliable"],
            }
            for r in read_lag_csv(ROOT / "analysis/lags/lag_frequency.csv")
        ],
        "R1",
    )
    r2_table = compare_table(
        [
            {
                "f_lo_hz": r["f_lo_hz"],
                "f_hi_hz": r["f_hi_hz"],
                "f_mean_hz": r["f_mean_hz"],
                "lag_s": r["lag_s"],
                "lag_err_s": r["lag_err_s"],
                "reliable": r["reliable"],
            }
            for r in json.loads((OUT / "r2_lag_frequency.json").read_text())
        ],
        [
            {
                "f_lo_hz": r["f_lo_hz"],
                "f_hi_hz": r["f_hi_hz"],
                "f_mean_hz": r["f_mean_hz"],
                "lag_s": r["lag_s"],
                "lag_err_s": r["lag_err_s"],
                "reliable": r["reliable"],
            }
            for r in read_lag_csv(ROOT / "analysis/r2/lag_frequency.csv")
        ],
        "R2",
    )

    r1_mean_mine = mine["R1"]["high_freq_mean_lag"]
    r1_mean_theirs = lags["high_freq_mean_lag"]["7e-4_to_5e-3_Hz"]
    r1_mean_delta = r1_mean_mine["mean_s"] - r1_mean_theirs["weighted_mean_lag_s"]
    r1_mean_ok = abs(r1_mean_delta) <= 0.10 * r1_mean_theirs["error_s"]
    r1_match = (
        r1_table["same_n"]
        and r1_table["same_freq"]
        and r1_table["same_reliable"]
        and not r1_table["reliable_bins_failing_0p10_err"]
        and r1_mean_ok
    )

    r2_mine = mine["R2"]["high_freq_mean_lag"]
    r2_delta = r2_mine["mean_s"] - r2["r2"]["weighted_mean_lag_s"]
    r2_err_delta = r2_mine["err_s"] - r2["r2"]["error_s"]
    r2_match = abs(r2_delta) <= 0.10 * r2["r2"]["error_s"] and abs(r2_err_delta) <= 0.10 * r2["r2"]["error_s"]

    compared = {
        "outcome_mine": cmp_mine["outcome"],
        "outcome_theirs": cmp_theirs["outcome"],
        "z_F_mine": cmp_mine["z_F"],
        "z_F_theirs": cmp_theirs["z_F"],
        "z_C_mine": cmp_mine["z_C"],
        "z_C_theirs": cmp_theirs["z_C"],
        "rho_mine": cmp_mine["rho"],
        "rho_theirs": cmp_theirs["rho"],
        "m_mine": cmp_mine["m_s"],
        "m_theirs": cmp_theirs["ours"]["m_s"],
        "e_mine": cmp_mine["e_s"],
        "e_theirs": cmp_theirs["ours"]["e_s"],
        "spread_mine": cmp_mine["own_spread_s"],
        "spread_theirs": cmp_theirs["own_spread_s"],
        "matches": (
            cmp_mine["outcome"] == cmp_theirs["outcome"]
            and abs(cmp_mine["z_F"] - cmp_theirs["z_F"]) <= 1e-6
            and abs(cmp_mine["m_s"] - cmp_theirs["ours"]["m_s"]) <= 1e-6
            and abs(cmp_mine["e_s"] - cmp_theirs["ours"]["e_s"]) <= 1e-6
            and abs(cmp_mine["own_spread_s"] - cmp_theirs["own_spread_s"]) <= 1e-4
        ),
    }

    # filter diagnostics
    filt_cmp = []
    for exp in filt["exposures"]:
        key = f"{exp['obsid']}_{exp['expo']}"
        mine_f = next(x for x in mine["filter"] if x["obsid"] == exp["obsid"] and x["expo"] == exp["expo"])
        filt_cmp.append(
            {
                "exposure": key,
                "centroid_offset_mine": mine_f["centroid"]["offset_arcsec"],
                "centroid_offset_theirs": exp["src_offset_from_RA_OBJ_arcsec"],
                "src_ra_mine": mine_f["centroid"]["ra"],
                "src_ra_theirs": exp["src_ra_deg"],
                "src_rawx_mine": mine_f["src_rawx"],
                "src_rawx_theirs": exp["src_rawx"],
                "backrat_mine": mine_f["backrat"],
                "backrat_theirs": exp["backratio"],
                "src_area_mine": mine_f["src_area"]["area_arcsec2"],
                "src_area_theirs": exp["src_area_arcsec2"],
                "bkg_area_mine": mine_f["bkg_area"]["area_arcsec2"],
                "bkg_area_theirs": exp["bkg_area_arcsec2"],
                "gti_total_s_mine": mine_f["net_gti_ks"] * 1000.0,
                "gti_total_s_theirs": exp["gti_total_s"],
            }
        )

    out = {
        "R3": r3,
        "R1": {
            "matches": r1_match,
            "mean_mine": r1_mean_mine,
            "mean_theirs": {
                "mean_s": r1_mean_theirs["weighted_mean_lag_s"],
                "err_s": r1_mean_theirs["error_s"],
            },
            "mean_delta_s": r1_mean_delta,
            "mean_within_0p10_err": r1_mean_ok,
            "table": r1_table,
        },
        "R2": {
            "matches": r2_match,
            "mean_mine": r2_mine,
            "mean_theirs": r2["r2"],
            "mean_delta_s": r2_delta,
            "err_delta_s": r2_err_delta,
            "table": r2_table,
        },
        "compared_R2": compared,
        "filter": filt_cmp,
    }
    (OUT / "phase2_comparison.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({
        "R3": r3,
        "R1_matches": r1_match,
        "R1_mean_delta_s": r1_mean_delta,
        "R1_reliable_fail": r1_table["reliable_bins_failing_0p10_err"],
        "R1_same_reliable": r1_table["same_reliable"],
        "R2_matches": r2_match,
        "R2_mean_delta_s": r2_delta,
        "compared_matches": compared["matches"],
        "compared_outcome": compared["outcome_mine"],
    }, indent=2))


if __name__ == "__main__":
    main()
