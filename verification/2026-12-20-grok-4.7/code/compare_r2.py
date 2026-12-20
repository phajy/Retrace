#!/usr/bin/env python3
"""Independent comparison of R2 with Fabian et al. 2009 SI, from results/r2/PLAN.md."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]


def outcome_from_zf(z_f, m_exists):
    if not m_exists:
        return "not covered by the plan"
    az = abs(z_f)
    if az <= 1:
        return "agrees"
    if az <= 2:
        return "agrees, with differences"
    return "does not agree"


def compare(m, e, T=-6.0, S=18.0, delta=0.5, own_spread=None):
    if m is None:
        return {
            "m": None,
            "e": e,
            "T": T,
            "S": S,
            "delta": delta,
            "z_F": None,
            "z_C": None,
            "rho": None,
            "outcome": "not covered by the plan",
            "consistent_with_zero": None,
        }
    z_f = (m - T) / math.sqrt(S ** 2 + delta ** 2)
    z_c = (m - T) / math.sqrt(e ** 2 + S ** 2 + delta ** 2)
    rho = e / S
    oc = outcome_from_zf(z_f, True)
    within = None
    if oc == "agrees, with differences" and own_spread is not None:
        within = abs(m - T) <= own_spread
    return {
        "m": m,
        "e": e,
        "T": T,
        "S": S,
        "delta": delta,
        "z_F": z_f,
        "z_C": z_c,
        "rho": rho,
        "errors": "similar" if 0.67 <= rho <= 1.5 else "differ",
        "outcome": oc,
        "abs_m_minus_T": abs(m - T),
        "own_spread": own_spread,
        "within_own_spread": within,
        "consistent_with_zero": abs(m) / e if e else None,
        "sign_reversed": {
            "T": -T,
            "z_F": (m - (-T)) / math.sqrt(S ** 2 + delta ** 2),
        },
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--summary", required=True, help="JSON with r2.mean_s and r2.err_s, or m/e")
    p.add_argument("--own-spread", type=float, default=None)
    p.add_argument("--out", required=True)
    args = p.parse_args()
    with open(args.summary) as f:
        s = json.load(f)
    if "r2" in s and isinstance(s["r2"], dict):
        m = s["r2"].get("mean_s")
        e = s["r2"].get("err_s")
    else:
        m = s.get("m", s.get("mean_s"))
        e = s.get("e", s.get("err_s"))
    own = args.own_spread
    if own is None and "own_spread" in s:
        os_ = s["own_spread"]
        own = os_.get("spread", os_) if isinstance(os_, dict) else os_
    result = compare(m, e, own_spread=own)
    # sensitivity values if present
    sens = {}
    for key in ("f_range_alt", "all_bins_reliable_or_not", "one_broad_bin", "pattern_max_12", "background_subtract_false"):
        if key in s and isinstance(s[key], dict) and s[key].get("mean_s") is not None:
            sens[key] = compare(s[key]["mean_s"], s[key]["err_s"], own_spread=own)
    result["sensitivity"] = sens
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
