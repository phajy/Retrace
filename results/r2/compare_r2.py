#!/usr/bin/env python3
"""Stage compare_r2: R2 against Fabian et al. 2009 (F09), under the rule registered in results/r2/PLAN.md.

Reads analysis/r2/summary.json (our R2, the reference variants, our own spread and the sensitivity values) and F09's
two numbers from params.yaml (section compare_r2, read by this stage only). Writes results/r2/comparison.json, whose
`outcome` key the status page reads.

The rule (PLAN.md, "Comparison rule"), with m +- e our R2, T +- S F09's number and delta its rounding (A-23, A-24):
  z_F = (m - T) / sqrt(S^2 + delta^2)          the main statistic; our error is not added (the same photons)
  z_C = (m - T) / sqrt(e^2 + S^2 + delta^2)    reported only
  rho = e / S                                  the errors are "similar" if 0.67 <= rho <= 1.5
  outcome: "agrees" if |z_F| <= 1; "agrees, with differences" if 1 < |z_F| <= 2, stating whether |m - T| is within our
  own spread; "does not agree" if |z_F| > 2; "not covered by the plan" if m does not exist (no reliable bin in range).
Reported alongside, never replacing the outcome: z_F with the sign of F09's number reversed (A-23), and z_F for each
sensitivity value and reference variant. Reported as a fact, not checked: |m| / e.

SIGN CONVENTION (as R1 and F09 Fig. 3): lag > 0 means the hard band (3-7 keV) lags the soft band (0.5-1 keV).

Usage:  python results/r2/compare_r2.py   (normally via `dvc repro compare_r2`, which runs test_compare_r2.py first)
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SUMMARY = ROOT / "analysis" / "r2" / "summary.json"
PLAN = ROOT / "results" / "r2" / "PLAN.md"
OUT = ROOT / "results" / "r2" / "comparison.json"

Z_AGREE = 1.0                 # |z_F| <= 1: agrees
Z_DIFFER = 2.0                # 1 < |z_F| <= 2: agrees, with differences; above: does not agree
RHO_SIMILAR = (0.67, 1.5)     # the errors are similar if rho = e / S is in this range (as for R1)
OUTCOMES = ("agrees", "agrees, with differences", "does not agree", "not covered by the plan")


def md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def z_f(m, T, S, delta):
    return (m - T) / math.sqrt(S ** 2 + delta ** 2)


def z_c(m, e, T, S, delta):
    return (m - T) / math.sqrt(e ** 2 + S ** 2 + delta ** 2)


def classify(z):
    """The registered outcome for a z_F (None when our R2 does not exist)."""
    if z is None:
        return OUTCOMES[3]
    if abs(z) <= Z_AGREE:
        return OUTCOMES[0]
    if abs(z) <= Z_DIFFER:
        return OUTCOMES[1]
    return OUTCOMES[2]


def value(entry):
    """(lag, error) from the shapes analysis/r2/summary.json uses, or None."""
    if not entry:
        return None
    if "value" in entry:
        return value(entry["value"])
    if "weighted_mean_lag_s" in entry:
        return entry["weighted_mean_lag_s"], entry["error_s"]
    if "lag_s" in entry:
        return entry["lag_s"], entry["lag_err_s"]
    raise ValueError(f"no value in {entry}")


def check_inputs(summary):
    """Refuse a summary that is not a registered run of the r2 stage whose checks passed."""
    problems = []
    if summary.get("label"):
        problems.append(f"it is a labelled test run ({summary['label']})")
    if not (summary.get("registration") or {}).get("commit"):
        problems.append("it records no registration commit")
    if not (summary.get("identity_check") or {}).get("passed"):
        problems.append("its identity check did not pass")
    for k in ("self_test_sign", "stingray_cross_check"):
        if not (summary.get(k) or {}).get("passed"):
            problems.append(f"its {k} did not pass")
    if problems:
        raise ValueError("analysis/r2/summary.json cannot be compared: " + "; ".join(problems))


def compare(summary, f09):
    T, S, delta = float(f09["f09_mean_lag_s"]), float(f09["f09_error_s"]), float(f09["rounding_s"])
    ours = value(summary["r2"])
    if ours is None:
        m = e = zF = zC = rho = None
        reason = "no reliable bin has a frequency in the R2 range, so our R2 does not exist"
    else:
        m, e = ours
        zF, zC, rho = z_f(m, T, S, delta), z_c(m, e, T, S, delta), e / S
        a = abs(zF)
        reason = (f"|z_F| = {a:.3f} <= {Z_AGREE:g}" if a <= Z_AGREE else
                  f"{Z_AGREE:g} < |z_F| = {a:.3f} <= {Z_DIFFER:g}" if a <= Z_DIFFER else
                  f"|z_F| = {a:.3f} > {Z_DIFFER:g}")
    outcome = classify(zF)
    spread = summary["own_spread"]["value_s"]
    within = None if m is None or spread is None else abs(m - T) <= spread

    def side(entry):
        v = value(entry)
        return None if v is None else {"lag_s": v[0], "error_s": v[1], "z_F": z_f(v[0], T, S, delta)}

    sens = {k: side(v) for k, v in summary["sensitivity"].items()}
    sens["sign_of_F09_value_reversed"] = (None if m is None else
                                          {"T_s": -T, "z_F": z_f(m, -T, S, delta), "outcome_would_be": classify(z_f(m, -T, S, delta))})
    return {
        "what": "R2 against F09's mean lag above 7e-4 Hz between 0.5-1 keV and 3-7 keV (Supplementary Information), "
                "under the rule registered in results/r2/PLAN.md.",
        "sign_convention": "lag > 0: hard (3-7 keV) lags soft (0.5-1 keV); F09's value taken in the sense of its "
                           "Fig. 3 (A-23)",
        "f09": {"T_s": T, "S_s": S, "delta_s": delta,
                "note": "S taken as 1 sigma; delta: both numbers are given to the nearest second (A-24)"},
        "ours": {"m_s": m, "e_s": e, "n_bins": summary["r2"]["n_bins"] if summary["r2"] else 0,
                 "f_range_hz": summary["r2"]["f_range_hz"] if summary["r2"] else None},
        "z_F": zF,
        "z_C": zC,
        "rho": rho,
        "rho_similar": None if rho is None else RHO_SIMILAR[0] <= rho <= RHO_SIMILAR[1],
        "outcome": outcome,
        "outcome_reason": reason,
        "thresholds": {"agrees": f"|z_F| <= {Z_AGREE:g}", "agrees, with differences": f"{Z_AGREE:g} < |z_F| <= {Z_DIFFER:g}",
                       "does not agree": f"|z_F| > {Z_DIFFER:g}", "rho_similar": list(RHO_SIMILAR)},
        "difference_m_minus_T_s": None if m is None else m - T,
        "own_spread_s": spread,
        "own_spread_from": summary["own_spread"]["from"],
        "within_own_spread": within,
        "fact_not_checked": {"abs_m_over_e": abs(m) / e if m is not None and e > 0 else None,
                             "note": "whether our R2 is consistent with zero; F09's reading of its number (iron-L "
                                     "and iron-K varying together) is not part of R2"},
        "alongside_never_replacing_the_outcome": {
            "sensitivity": sens,
            "reference_variants": {k: side(v) for k, v in summary["reference_variants"].items()},
        },
    }


def main():
    P = yaml.safe_load(open(ROOT / "params.yaml"))
    summary = json.loads(SUMMARY.read_text())
    check_inputs(summary)
    out = compare(summary, P["compare_r2"])
    out["plan"] = {"path": "results/r2/PLAN.md", "md5": md5(PLAN),
                   "registered_commit": summary["registration"]["commit"]}
    out["inputs"] = {"analysis/r2/summary.json": md5(SUMMARY)}
    OUT.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({k: out[k] for k in ("ours", "f09", "z_F", "z_C", "rho", "outcome", "outcome_reason",
                                          "own_spread_s", "within_own_spread")}, indent=2))


if __name__ == "__main__":
    main()
