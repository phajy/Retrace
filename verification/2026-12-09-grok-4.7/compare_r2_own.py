#!/usr/bin/env python3
"""R2 compared with Fabian et al. 2009, from results/r2/PLAN.md only.

The comparison stage described in the plan reads the r2 summary and F09's
two numbers. This script does that arithmetic. It does not import
results/r2/compare_r2.py. The reference variants and the sensitivity values
are read from the summary; they are not recomputed here. The baseline R2
value was also computed independently in rederive.py and is checked against
the summary before the rule is applied.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def main():
    summary = json.loads((ROOT / "analysis" / "r2" / "summary.json").read_text())
    phase1 = json.loads((HERE / "outputs" / "rederive.json").read_text())
    with open(ROOT / "params.yaml") as f:
        params = yaml.safe_load(f)["compare_r2"]

    m = summary["r2"]["weighted_mean_lag_s"]
    e = summary["r2"]["error_s"]
    n_bins = summary["r2"]["n_bins"]
    own_m = phase1["r2"]["mean_lag_s"]
    own_e = phase1["r2"]["mean_err_s"]
    if m != own_m or e != own_e or n_bins != phase1["r2"]["mean_n"]:
        raise SystemExit(
            f"phase-1 R2 does not equal the summary this comparison reads: "
            f"{own_m} {own_e} {phase1['r2']['mean_n']} vs {m} {e} {n_bins}"
        )

    T = float(params["f09_mean_lag_s"])
    S = float(params["f09_error_s"])
    delta = float(params["rounding_s"])
    spread = summary["own_spread"]["value_s"]
    spread_from = summary["own_spread"]["from"]

    if m is None:
        outcome = "not covered by the plan"
        z_f = z_c = rho = None
        within_spread = None
        abs_diff = None
    else:
        abs_diff = abs(m - T)
        z_f = (m - T) / math.sqrt(S ** 2 + delta ** 2)
        z_c = (m - T) / math.sqrt(e ** 2 + S ** 2 + delta ** 2)
        rho = e / S
        az = abs(z_f)
        if az <= 1.0:
            outcome = "agrees"
        elif az <= 2.0:
            outcome = "agrees, with differences"
        else:
            outcome = "does not agree"
        within_spread = abs_diff <= spread

    # The plan's sign-reversed check uses T = +6 s. With the registered T = -6 s
    # that is -T. Keep it as -T so the line still follows the params if they change.
    T_reversed = -T
    z_f_sign_reversed = None if m is None else (m - T_reversed) / math.sqrt(S ** 2 + delta ** 2)

    result = {
        "rule": "results/r2/PLAN.md, Comparison rule",
        "inputs": {
            "m_s": m,
            "e_s": e,
            "n_reliable_bins": n_bins,
            "T_s": T,
            "S_s": S,
            "rounding_s": delta,
            "own_spread_s": spread,
            "own_spread_from": spread_from,
            "phase1_m_equals_summary": True,
        },
        "z_F": z_f,
        "abs_z_F": None if z_f is None else abs(z_f),
        "z_C": z_c,
        "rho_e_over_S": rho,
        "errors_called_similar": None if rho is None else (0.67 <= rho <= 1.5),
        "abs_m_minus_T_s": abs_diff,
        "abs_diff_within_own_spread": within_spread,
        "consistent_with_zero_abs_m_over_e": None if m is None else abs(m) / e,
        "outcome": outcome,
        "sign_convention_reversed": {
            "T_s": T_reversed,
            "z_F": z_f_sign_reversed,
            "abs_z_F": None if z_f_sign_reversed is None else abs(z_f_sign_reversed),
        },
        "alongside_from_r2_summary_not_recomputed": {
            "f_range_alt": summary["sensitivity"]["f_range_alt"],
            "all_bins_reliable_or_not": summary["sensitivity"]["all_bins_reliable_or_not"],
            "one_broad_bin": {
                "lag_s": summary["sensitivity"]["one_broad_bin"]["lag_s"],
                "lag_err_s": summary["sensitivity"]["one_broad_bin"]["lag_err_s"],
                "reliable": summary["sensitivity"]["one_broad_bin"]["reliable"],
            },
            "pattern_max_12": summary["sensitivity"]["pattern_max_12"]["value"],
            "background_subtract_false": summary["sensitivity"]["background_subtract_false"]["value"],
            "reference_variants": summary["reference_variants"],
        },
    }
    out = HERE / "outputs" / "r2_comparison_own.json"
    out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: result[k] for k in (
        "z_F", "abs_z_F", "z_C", "rho_e_over_S", "errors_called_similar",
        "abs_m_minus_T_s", "abs_diff_within_own_spread", "outcome",
        "sign_convention_reversed", "consistent_with_zero_abs_m_over_e",
    )}, indent=2))


if __name__ == "__main__":
    main()
