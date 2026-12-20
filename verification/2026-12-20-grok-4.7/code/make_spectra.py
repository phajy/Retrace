#!/usr/bin/env python3
"""Build unbinned spectra for the comparison, using the verifier's own reduction.

Baseline and A-19 reference variants. Does not import the explainer's code.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "code"))

import rederive as rd  # noqa: E402

OUT = HERE / "outputs_compare" / "spectra"


def unbinned(segments_soft, segments_hard, dt):
    n = segments_soft[0].size
    freqs_all = np.fft.rfftfreq(n, d=dt)
    use = (freqs_all > 0) & (freqs_all < 0.5 / dt - 1e-15)
    freqs = freqs_all[use]
    C_acc = Ps_acc = Ph_acc = None
    n_seg = len(segments_soft)
    for s, h in zip(segments_soft, segments_hard):
        S = np.fft.rfft(s - s.mean())[use]
        H = np.fft.rfft(h - h.mean())[use]
        C = np.conjugate(H) * S
        Ps = np.abs(S) ** 2
        Ph = np.abs(H) ** 2
        if C_acc is None:
            C_acc, Ps_acc, Ph_acc = C, Ps, Ph
        else:
            C_acc += C
            Ps_acc += Ps
            Ph_acc += Ph
    return freqs, C_acc / n_seg, Ps_acc / n_seg, Ph_acc / n_seg, n_seg


def choose_window_length(lc, segment_s, max_gap_fill_s, placement="a09"):
    dt = lc["dt"]
    n_seg = int(round(segment_s / dt))
    max_gap_bins = int(round(max_gap_fill_s / dt))
    is_gap = lc["fracexp"] < (1.0 - 1e-9)
    n = lc["n_bins"]
    outside = (1.0 - lc["in_flaregti"]) * dt
    allowed = rd.valid_window_mask(is_gap, max_gap_bins)
    candidates = []
    for start in range(0, n - n_seg + 1):
        sl = slice(start, start + n_seg)
        if is_gap[start] or is_gap[start + n_seg - 1]:
            continue
        if not np.all(allowed[sl]):
            continue
        candidates.append((start, float(np.sum(outside[sl]))))
    if not candidates:
        raise RuntimeError("no valid window")
    if placement == "end":
        start, score = candidates[-1]
    else:
        start, score = min(candidates, key=lambda x: (x[1], x[0]))
    return {
        "start_bin": start,
        "n_seg": n_seg,
        "outside_s": score,
        "t_start": float(lc["t_start"][start]),
        "t_stop": float(lc["t_stop"][start + n_seg - 1]),
    }


def extract_segments_varlen(lc, window, params, background_subtract=True):
    sl = slice(window["start_bin"], window["start_bin"] + window["n_seg"])
    is_gap = lc["fracexp"][sl] < (1.0 - 1e-9)
    soft, hard, var_s, var_h = rd.net_lightcurve(lc, background_subtract)
    soft_w = rd.fill_gaps(soft[sl], is_gap)
    hard_w = rd.fill_gaps(hard[sl], is_gap)
    fully = ~is_gap
    n_seg_bins = window["n_seg"]
    noise_s = float(np.mean(var_s[sl][fully])) * n_seg_bins
    noise_h = float(np.mean(var_h[sl][fully])) * n_seg_bins
    return soft_w, hard_w, noise_s, noise_h


def save_spectrum(path, freqs, C, Ps, Ph, noise_s, noise_h, n_seg, meta):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(
        path,
        freqs=freqs,
        C=C,
        Ps=Ps,
        Ph=Ph,
        noise_soft=np.array([noise_s]),
        noise_hard=np.array([noise_h]),
        n_seg=np.array([n_seg]),
    )
    with open(path.with_suffix(".json"), "w") as f:
        json.dump(meta, f, indent=2)
        f.write("\n")


def build_all(bands_key="r1"):
    params = rd.load_params()
    raw_dir = rd.ROOT / "reduction" / "raw"
    included = [e for e in params["exposures"] if e["include"]]
    bands = params["lightcurves"]["bands_kev"] if bands_key == "r1" else params["r2"]["bands_kev"]

    lcs = []
    for exp in included:
        events, fsum, gtis = rd.process_filter(exp["obsid"], exp["expo"], params, raw_dir)
        lc = rd.build_lightcurve(
            events, gtis, params, bands, params["lightcurves"]["pattern_max"], fsum["backrat"]
        )
        lcs.append(lc)

    variants = {
        "baseline": {"segment_s": 100000, "placement": "a09"},
        "win95": {"segment_s": 95000, "placement": "a09"},
        "win90": {"segment_s": 90000, "placement": "a09"},
        "win80": {"segment_s": 80000, "placement": "a09"},
        "win_end": {"segment_s": 100000, "placement": "end"},
    }
    OUT.mkdir(parents=True, exist_ok=True)
    written = {}
    dt = params["lightcurves"]["dt_s"]
    for name, spec in variants.items():
        segs_s, segs_h = [], []
        ns_list, nh_list = [], []
        windows = []
        for lc in lcs:
            win = choose_window_length(
                lc, spec["segment_s"], params["lags"]["max_gap_fill_s"], spec["placement"]
            )
            s, h, ns, nh = extract_segments_varlen(lc, win, params, True)
            segs_s.append(s)
            segs_h.append(h)
            ns_list.append(ns)
            nh_list.append(nh)
            windows.append(win)
        freqs, C, Ps, Ph, n_seg = unbinned(segs_s, segs_h, dt)
        noise_s = float(np.mean(ns_list))
        noise_h = float(np.mean(nh_list))
        path = OUT / f"{bands_key}_{name}.npz"
        save_spectrum(
            path,
            freqs,
            C,
            Ps,
            Ph,
            noise_s,
            noise_h,
            n_seg,
            {"variant": name, "bands": bands_key, "windows": windows, "segment_s": spec["segment_s"]},
        )
        written[name] = str(path)
        print(f"wrote {path}")
    return written


if __name__ == "__main__":
    key = sys.argv[1] if len(sys.argv) > 1 else "r1"
    build_all(key)
