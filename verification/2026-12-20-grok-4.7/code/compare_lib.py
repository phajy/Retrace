#!/usr/bin/env python3
"""Shared helpers for the verifier's R1 and R2 comparisons with F09.

Written from results/compare/PLAN.md, results/compare/DIGITISE.md and
results/r2/PLAN.md. Does not import the explainer's comparison code.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np
from stingray.fourier import intrinsic_coherence

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]


def read_points(path):
    rows = []
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            def num(key):
                v = row.get(key, "")
                return float(v) if v not in ("", None) else None

            rows.append(
                {
                    "point": int(row["point"]),
                    "f_hz": num("f_hz"),
                    "lag_s": num("lag_s"),
                    "lag_top_s": num("lag_top_s"),
                    "lag_bottom_s": num("lag_bottom_s"),
                    "f_left_hz": num("f_left_hz"),
                    "f_right_hz": num("f_right_hz"),
                }
            )
    rows.sort(key=lambda r: r["f_hz"])
    return rows


def load_digitised():
    ay = read_points(ROOT / "results/compare/digitised/ay/points.csv")
    ai = read_points(ROOT / "results/compare/digitised/ai-grok-4.7-2026-11-20/points.csv")
    with open(ROOT / "results/compare/digitised/ay/digitisation.json") as f:
        ay_meta = json.load(f)
    with open(ROOT / "results/compare/digitised/ai-grok-4.7-2026-11-20/digitisation.json") as f:
        ai_meta = json.load(f)
    return ay, ai, ay_meta, ai_meta


def lag_axis_range(meta):
    lo, hi = meta["y_axis"]["plotted_range"]
    return abs(hi - lo)


def combine_digitised(ay, ai, ay_meta, ai_meta):
    """Amendment 2: F09 values from the AI vector reading; delta from both."""
    n = min(len(ay), len(ai))
    y_range = lag_axis_range(ai_meta)
    floor = 0.005 * y_range
    points = []
    unmatched = {
        "ay_only": [p["point"] for p in ay[n:]],
        "ai_only": [p["point"] for p in ai[n:]],
        "n_ay": len(ay),
        "n_ai": len(ai),
    }
    for i in range(n):
        a, b = ay[i], ai[i]
        S = 0.5 * (b["lag_top_s"] - b["lag_bottom_s"])
        S_ay = 0.5 * (a["lag_top_s"] - a["lag_bottom_s"])
        d_lag = abs(a["lag_s"] - b["lag_s"])
        d_freq_dex = abs(math.log10(a["f_hz"]) - math.log10(b["f_hz"]))
        agree = (d_lag < 0.25 * S) and (d_freq_dex < 0.02)
        delta = max(0.5 * abs(a["lag_s"] - b["lag_s"]), floor)
        delta_top = max(0.5 * abs(a["lag_top_s"] - b["lag_top_s"]), floor)
        delta_bot = max(0.5 * abs(a["lag_bottom_s"] - b["lag_bottom_s"]), floor)
        mean = {
            "f_hz": 0.5 * (a["f_hz"] + b["f_hz"]),
            "lag_s": 0.5 * (a["lag_s"] + b["lag_s"]),
            "lag_top_s": 0.5 * (a["lag_top_s"] + b["lag_top_s"]),
            "lag_bottom_s": 0.5 * (a["lag_bottom_s"] + b["lag_bottom_s"]),
            "f_left_hz": 0.5 * (a["f_left_hz"] + b["f_left_hz"]),
            "f_right_hz": 0.5 * (a["f_right_hz"] + b["f_right_hz"]),
        }
        points.append(
            {
                "point": i + 1,
                "ay": a,
                "ai": b,
                "f09": {
                    "f_hz": b["f_hz"],
                    "lag_s": b["lag_s"],
                    "lag_top_s": b["lag_top_s"],
                    "lag_bottom_s": b["lag_bottom_s"],
                    "f_left_hz": b["f_left_hz"],
                    "f_right_hz": b["f_right_hz"],
                    "S": S,
                    "delta": delta,
                    "asymmetry_s": (b["lag_top_s"] - b["lag_s"]) - (b["lag_s"] - b["lag_bottom_s"]),
                },
                "mean_reading": mean,
                "agreement": {
                    "d_lag_s": d_lag,
                    "d_freq_dex": d_freq_dex,
                    "S_ai": S,
                    "S_ay": S_ay,
                    "agree": agree,
                },
                "delta_top": delta_top,
                "delta_bottom": delta_bot,
            }
        )
    return points, unmatched, floor, y_range


def f09_bin_edges(points, source="ai"):
    """Horizontal bar ends. Amendment 2: vector reading ends."""
    edges_left = []
    edges_right = []
    for p in points:
        src = p["ai"] if source == "ai" else (p["ay"] if source == "ay" else p["mean_reading"])
        edges_left.append(src["f_left_hz"])
        edges_right.append(src["f_right_hz"])
    # Build a single edge list. Vector segments share ends; averaged ends may not.
    edges = [edges_left[0]]
    gaps = []
    for i in range(len(points)):
        right = edges_right[i]
        if i + 1 < len(points):
            nxt = edges_left[i + 1]
            if abs(math.log10(right) - math.log10(nxt)) > 1e-6:
                gaps.append({"after_point": i + 1, "right": right, "next_left": nxt})
                edges.append(0.5 * (right + nxt))  # midpoint of a gap, recorded
            else:
                edges.append(right)
        else:
            edges.append(right)
    return np.asarray(edges, float), gaps


def geometric_midpoint_edges(freqs):
    freqs = np.asarray(freqs, float)
    mids = np.sqrt(freqs[:-1] * freqs[1:])
    # first and last extrapolated with mean spacing of neighbouring points
    # spacing in log: mean of neighbour log ratios
    logf = np.log(freqs)
    left_space = logf[1] - logf[0]
    right_space = logf[-1] - logf[-2]
    first = math.exp(logf[0] - left_space)
    last = math.exp(logf[-1] + right_space)
    return np.concatenate([[first], mids, [last]])


def shift_edges(edges, frac):
    """Move every edge by frac of the local bin width in log frequency.

    For an interior edge, the local width is the median bin width, as the plan
    says 'of the median bin width (in log frequency)' for R1 reference variants.
    """
    edges = np.asarray(edges, float)
    loge = np.log(edges)
    widths = np.diff(loge)
    median_w = float(np.median(widths))
    return np.exp(loge + frac * median_w)


def rebin_spectrum(freqs, C, Ps, Ph, edges, noise_s, noise_h, n_seg):
    rows = []
    for i in range(len(edges) - 1):
        flo, fhi = float(edges[i]), float(edges[i + 1])
        in_bin = (freqs >= flo) & (freqs < fhi)
        m = int(np.sum(in_bin))
        if m == 0:
            rows.append(
                {
                    "bin": i + 1,
                    "f_lo_hz": flo,
                    "f_hi_hz": fhi,
                    "n_freq": 0,
                    "compared": False,
                    "reliable": False,
                }
            )
            continue
        Cb = C[in_bin].mean()
        Psb = float(Ps[in_bin].mean())
        Phb = float(Ph[in_bin].mean())
        f_mean = float(freqs[in_bin].mean())
        phase = float(np.angle(Cb))
        lag = phase / (2.0 * math.pi * f_mean)
        coh = float((np.abs(Cb) ** 2) / (Psb * Phb)) if Psb > 0 and Phb > 0 else float("nan")
        K = n_seg * m
        if coh >= 1.0 or not np.isfinite(coh) or coh <= 0:
            phase_err = 0.0 if (np.isfinite(coh) and coh >= 1.0) else float("nan")
        else:
            phase_err = math.sqrt((1.0 - coh) / (2.0 * coh * K))
        lag_err = phase_err / (2.0 * math.pi * f_mean) if np.isfinite(phase_err) else float("nan")
        ic = intrinsic_coherence(
            Cb, Psb, Phb, noise_s, noise_h, K, adjust_bias=False
        )
        ic = float(np.asarray(ic).reshape(-1)[0])
        reliable = bool(np.isfinite(ic) and K >= 30)
        rows.append(
            {
                "bin": i + 1,
                "f_lo_hz": flo,
                "f_hi_hz": fhi,
                "f_mean_hz": f_mean,
                "n_freq": m,
                "K": K,
                "lag_s": lag,
                "lag_err_s": lag_err,
                "coherence_raw": coh,
                "coherence_intrinsic": ic,
                "reliable": reliable,
                "compared": True,
            }
        )
    return rows


def sign_change_frequency(freqs, lags):
    """Log-linear interpolation of the first/only zero crossing.

    Returns (f_cross, i_left, i_right, n_crossings). Indices are 0-based bin indices.
    """
    freqs = np.asarray(freqs, float)
    lags = np.asarray(lags, float)
    crossings = []
    for i in range(len(lags) - 1):
        if not (np.isfinite(lags[i]) and np.isfinite(lags[i + 1])):
            continue
        if lags[i] == 0:
            crossings.append((float(freqs[i]), i, i))
            continue
        if lags[i] * lags[i + 1] < 0:
            # lag linear in log frequency
            x0, x1 = math.log(freqs[i]), math.log(freqs[i + 1])
            y0, y1 = lags[i], lags[i + 1]
            xc = x0 + (0 - y0) * (x1 - x0) / (y1 - y0)
            crossings.append((math.exp(xc), i, i + 1))
    if lags[-1] == 0:
        crossings.append((float(freqs[-1]), len(lags) - 1, len(lags) - 1))
    if len(crossings) != 1:
        return None, None, None, len(crossings)
    f, i0, i1 = crossings[0]
    return f, i0, i1, 1


def weighted_mean_range(freqs, lags, errs, f_lo, f_hi, deltas=None):
    freqs = np.asarray(freqs, float)
    lags = np.asarray(lags, float)
    errs = np.asarray(errs, float)
    sel = (freqs >= f_lo) & (freqs < f_hi) & np.isfinite(lags) & np.isfinite(errs) & (errs > 0)
    if not np.any(sel):
        return None
    w = 1.0 / errs[sel] ** 2
    mean = float(np.sum(w * lags[sel]) / np.sum(w))
    err = float(np.sqrt(1.0 / np.sum(w)))
    out = {"mean_s": mean, "err_s": err, "n": int(sel.sum()), "indices": np.flatnonzero(sel).tolist()}
    if deltas is not None:
        deltas = np.asarray(deltas, float)
        out["delta_m"] = float(np.sum(w * deltas[sel]) / np.sum(w))
    return out


def classify_amendment1(z_mean, sign_ours, sign_f09, within_spread, opposite_2sig, spread_ok):
    reasons = []
    # Does not agree
    if z_mean is not None and abs(z_mean) > 2:
        reasons.append("|z_mean| > 2")
    if opposite_2sig:
        reasons.append("opposite signs, each > 2 sigma from zero")
    if sign_ours["n"] != 1 or sign_f09["n"] != 1:
        sign_problem = "sign change is not a single crossing"
    else:
        sign_problem = None
        # more than one bin away: pair indices differ by more than 1
        if abs(sign_ours["i_left"] - sign_f09["i_left"]) > 1:
            reasons.append("sign change more than one bin away")
    if reasons:
        return "does not agree", reasons

    agrees_bits = []
    fail_agree = []
    if z_mean is None:
        fail_agree.append("weighted mean has no bin that counts")
    elif abs(z_mean) > 1:
        fail_agree.append("|z_mean| > 1")
    if sign_problem:
        fail_agree.append(sign_problem)
    elif abs(sign_ours["i_left"] - sign_f09["i_left"]) > 1:
        fail_agree.append("sign change not in the same or adjacent pair")
    # adjacent pair: |i_left difference| <= 1
    if not spread_ok:
        fail_agree.append("our own spread cannot be computed")
    elif not within_spread:
        fail_agree.append("F09 points outside our own spread")

    if not fail_agree:
        return "agrees", []
    # not covered: none of the difference criteria, but an agrees criterion cannot be applied
    cannot_apply = []
    if z_mean is None:
        cannot_apply.append("weighted mean has no bin that counts")
    if sign_problem:
        cannot_apply.append(sign_problem)
    if not spread_ok:
        cannot_apply.append("our own spread cannot be computed")
    if cannot_apply and not (
        (z_mean is not None and abs(z_mean) > 1) or (spread_ok and not within_spread)
    ):
        # if the only issues are cannot-apply, not covered
        extra = [r for r in fail_agree if r not in cannot_apply]
        if not extra:
            return "not covered by the plan", cannot_apply
    return "agrees, with differences", fail_agree


def classify_original(z_f_count, sign_ours, sign_f09, opposite_2sig):
    reasons = []
    if any(abs(z) > 2 for z in z_f_count):
        reasons.append("a bin with |z_F| > 2")
    if opposite_2sig:
        reasons.append("opposite signs, each > 2 sigma from zero")
    if sign_ours["n"] == 1 and sign_f09["n"] == 1:
        if abs(sign_ours["i_left"] - sign_f09["i_left"]) > 1:
            reasons.append("sign change more than one bin away")
    else:
        # original plan does not list this as not-covered; treat as cannot confirm agrees
        pass
    if reasons:
        return "does not agree", reasons
    if sign_ours["n"] != 1 or sign_f09["n"] != 1:
        return "not covered by the plan", ["sign change is not a single crossing"]
    between = [z for z in z_f_count if 1 < abs(z) <= 2]
    if all(abs(z) <= 1 for z in z_f_count) and abs(sign_ours["i_left"] - sign_f09["i_left"]) <= 1:
        return "agrees", []
    if all(abs(z) <= 2 for z in z_f_count) and between:
        return "agrees, with differences", [f"{len(between)} bins with 1 < |z_F| <= 2"]
    if all(abs(z) <= 1 for z in z_f_count):
        return "agrees, with differences", ["sign change not in the same or adjacent pair"]
    return "agrees, with differences", ["did not meet agrees or does-not-agree"]


def dump(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=2)
        f.write("\n")
