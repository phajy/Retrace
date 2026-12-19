#!/usr/bin/env python3
"""Independent comparison of R2 with Fabian et al. 2009, written from results/r2/PLAN.md.

Reads the r2 stage summary and the compare_r2 section of params.yaml.
Does not import the explainer's comparison code.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "outputs"


def load_json(path: Path):
    with open(path) as f:
        return json.load(f)


def as_mean_err(obj, label):
    """Accept a few plausible layouts for a value with an error."""
    if obj is None:
        return None, None
    if isinstance(obj, (int, float)):
        raise ValueError(f"{label}: got a bare number, expected a value with an error")
    if isinstance(obj, dict):
        mean = None
        err = None
        if "value" in obj and isinstance(obj["value"], dict):
            return as_mean_err(obj["value"], label)
        for k in (
            "weighted_mean_lag_s",
            "mean_s",
            "lag_s",
            "value_s",
            "r2_s",
            "m",
            "value",
            "mean",
            "lag",
        ):
            if k in obj and obj[k] is not None and not isinstance(obj[k], dict):
                mean = float(obj[k])
                break
        for k in ("err_s", "error_s", "lag_err_s", "e", "error", "err", "sigma"):
            if k in obj and obj[k] is not None:
                err = float(obj[k])
                break
        if mean is None and "r2" in obj:
            return as_mean_err(obj["r2"], label)
        return mean, err
    raise ValueError(f"{label}: cannot parse {type(obj)}")


def find_r2(summary):
    for key in ("r2", "R2", "value", "baseline"):
        if key in summary:
            mean, err = as_mean_err(summary[key], key)
            if mean is not None:
                return mean, err, key
    # Sometimes the summary stores the mean at the top level.
    mean, err = as_mean_err(summary, "summary")
    if mean is not None:
        return mean, err, "summary"
    raise KeyError("could not find the R2 value in summary.json")


def variant_values(summary):
    """Collect variant means used for our own spread."""
    variants = []
    block = None
    for key in ("reference_variants", "own_spread", "variants", "spread"):
        if key in summary and key != "own_spread":
            block = summary[key]
            break
    if block is None and "reference_variants" in summary:
        block = summary["reference_variants"]
    if block is None:
        return variants, None
    items = None
    if isinstance(block, dict):
        for key in ("variants", "values", "reference_variants", "items"):
            if key in block:
                items = block[key]
                break
        if items is None:
            # dict of name -> value
            items = {k: v for k, v in block.items() if k not in ("spread_s", "largest", "left_out_no_reliable_bin", "max_abs_diff_s")}
    else:
        items = block
    if isinstance(items, dict):
        iterable = items.items()
    else:
        iterable = []
        for i, v in enumerate(items or []):
            name = v.get("name", v.get("id", str(i))) if isinstance(v, dict) else str(i)
            iterable.append((name, v))
    for name, v in iterable:
        if isinstance(v, dict) and v.get("mean_s", v.get("value", v.get("m"))) is None and v.get("r2") is None:
            # left out or metadata
            if v.get("left_out") or v.get("no_reliable_bin"):
                variants.append({"name": name, "mean_s": None, "left_out": True})
                continue
        try:
            mean, err = as_mean_err(v, name)
        except Exception:
            continue
        variants.append({"name": name, "mean_s": mean, "err_s": err, "left_out": mean is None})
    recorded = None
    spread_block = summary.get("own_spread")
    if isinstance(spread_block, dict):
        for k in ("value_s", "spread_s", "max_abs_diff_s", "own_spread_s"):
            if k in spread_block and isinstance(spread_block[k], (int, float)):
                recorded = float(spread_block[k])
                break
    elif isinstance(block, dict):
        for k in ("spread_s", "max_abs_diff_s", "own_spread_s", "value_s"):
            if k in block and isinstance(block[k], (int, float)):
                recorded = float(block[k])
                break
    return variants, recorded


def sensitivity(summary):
    keys = [
        "f_range_alt",
        "all_bins_reliable_or_not",
        "one_broad_bin",
        "pattern_max_12",
        "background_subtract_false",
    ]
    out = {}
    src = summary.get("sensitivity", summary)
    for k in keys:
        if k in src:
            try:
                mean, err = as_mean_err(src[k], k)
            except Exception:
                mean, err = None, None
            out[k] = {"mean_s": mean, "err_s": err, "raw": src[k]}
        elif k in summary:
            try:
                mean, err = as_mean_err(summary[k], k)
            except Exception:
                mean, err = None, None
            out[k] = {"mean_s": mean, "err_s": err, "raw": summary[k]}
    return out


def outcome_from_zf(z_f, m_exists):
    if not m_exists:
        return "not covered by the plan"
    az = abs(z_f)
    if az <= 1:
        return "agrees"
    if az <= 2:
        return "agrees, with differences"
    return "does not agree"


def main():
    summary_path = ROOT / "analysis" / "r2" / "summary.json"
    params_path = ROOT / "params.yaml"
    summary = load_json(summary_path)
    with open(params_path) as f:
        params = yaml.safe_load(f)
    pub = params["compare_r2"]
    T = float(pub["f09_mean_lag_s"])
    S = float(pub["f09_error_s"])
    delta = float(pub["rounding_s"])

    m, e, r2_key = find_r2(summary)
    m_exists = m is not None and e is not None
    variants, recorded_spread = variant_values(summary)
    usable = [v for v in variants if v.get("mean_s") is not None]
    if usable and m is not None:
        diffs = [(abs(v["mean_s"] - m), v["name"], v["mean_s"]) for v in usable]
        diffs.sort(reverse=True)
        own_spread = diffs[0][0]
        spread_variant = diffs[0][1]
    else:
        own_spread = recorded_spread
        spread_variant = None

    if m_exists:
        z_f = (m - T) / math.sqrt(S ** 2 + delta ** 2)
        z_c = (m - T) / math.sqrt(e ** 2 + S ** 2 + delta ** 2)
        rho = e / S
        z_f_reversed = (m - (+6.0)) / math.sqrt(S ** 2 + delta ** 2)
        consistent_with_zero = abs(m) / e if e else None
        abs_diff = abs(m - T)
        within_spread = (own_spread is not None) and (abs_diff <= own_spread)
    else:
        z_f = z_c = rho = z_f_reversed = consistent_with_zero = abs_diff = None
        within_spread = None

    outcome = outcome_from_zf(z_f, m_exists)
    result = {
        "plan": "results/r2/PLAN.md",
        "inputs": {
            "summary": str(summary_path.relative_to(ROOT)),
            "r2_key_used": r2_key,
            "T_s": T,
            "S_s": S,
            "delta_s": delta,
        },
        "m_s": m,
        "e_s": e,
        "z_F": z_f,
        "z_C": z_c,
        "rho": rho,
        "errors_similar": (rho is not None) and (0.67 <= rho <= 1.5),
        "outcome": outcome,
        "abs_m_minus_T_s": abs_diff,
        "own_spread_s": own_spread,
        "own_spread_variant": spread_variant,
        "recorded_spread_s": recorded_spread,
        "abs_diff_within_own_spread": within_spread,
        "z_F_sign_reversed_T_plus_6": z_f_reversed,
        "consistent_with_zero_abs_m_over_e": consistent_with_zero,
        "variants": variants,
        "sensitivity": sensitivity(summary),
        "summary_keys": sorted(summary.keys()),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    out_path = OUT / "r2_comparison.json"
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(json.dumps({k: result[k] for k in ("m_s", "e_s", "z_F", "z_C", "rho", "outcome", "own_spread_s")}, indent=2))
    print("Wrote", out_path)


if __name__ == "__main__":
    main()
