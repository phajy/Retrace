#!/usr/bin/env python3
"""Second version of the R1 comparison, written AFTER seeing the explainer's comparison.

The first version (compare_r1.py / run_comparison.py) is the one the outcome is based on.
This version changes only two choices:
  * the high-frequency weighted means use only bins where our re-binned lag is reliable;
  * the sign change is taken from the reliable bins of our spectrum, and from all F09 points.
It exists to show why the first version's z_mean and original-plan outcome differed.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SRC = HERE / "outputs_compare" / "r1_comparison.json"
OUT = HERE / "outputs_compare" / "r1_comparison_v2_reliable_means.json"


def wmean(rows, lag_key, err_key):
    w = [1.0 / r[err_key] ** 2 for r in rows]
    mean = sum(wi * r[lag_key] for wi, r in zip(w, rows)) / sum(w)
    err = math.sqrt(1.0 / sum(w))
    return mean, err


def sign_change(freqs, lags):
    crossings = []
    for i in range(len(lags) - 1):
        if lags[i] * lags[i + 1] < 0:
            x0, x1 = math.log(freqs[i]), math.log(freqs[i + 1])
            xc = x0 + (0 - lags[i]) * (x1 - x0) / (lags[i + 1] - lags[i])
            crossings.append((math.exp(xc), i, i + 1))
    return crossings


def main():
    first = json.load(open(SRC))
    rows = [t for t in first["baseline"]["table"] if t.get("compared")]
    rel = [t for t in rows if t["reliable"] and 7e-4 <= t["f_f09_hz"] < 5e-3]
    mo, eo = wmean(rel, "tau_s", "sigma_s")
    mf, ef = wmean(rel, "T_s", "S_s")
    w = [1.0 / t["S_s"] ** 2 for t in rel]
    dm = sum(wi * t["delta_s"] for wi, t in zip(w, rel)) / sum(w)
    z_mean = (mo - mf) / math.sqrt(ef ** 2 + dm ** 2)

    ours_rel = [t for t in rows if t["reliable"]]
    sc_ours = sign_change([t["f_mean_hz"] for t in ours_rel], [t["tau_s"] for t in ours_rel])
    sc_f09 = sign_change([t["f_f09_hz"] for t in rows], [t["T_s"] for t in rows])

    out = {
        "note": "diagnostic second version; outcome of the check is based on the first version",
        "n_bins_in_mean": len(rel),
        "points_in_mean": [t["point"] for t in rel],
        "m_ours": {"mean_s": mo, "err_s": eo},
        "m_f09": {"mean_s": mf, "err_s": ef, "delta_m": dm},
        "z_mean": z_mean,
        "sign_ours": sc_ours,
        "sign_f09": sc_f09,
        "first_version_z_mean": first["baseline"]["z_mean"],
        "first_version_outcome_amendment1": first["outcome_amendment1"],
        "first_version_outcome_original": first["outcome_original"],
    }
    with open(OUT, "w") as f:
        json.dump(out, f, indent=2)
        f.write("\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
