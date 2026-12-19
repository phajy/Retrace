#!/usr/bin/env python3
"""Independent re-derivation of R1, R2 and R3 from the raw PPS event lists.

Written from the method files only (docs/, params.yaml, dvc.yaml, stage EXPLAIN.md).
Does not import or read the explainer's pipeline code.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import yaml
from astropy.io import fits
from astropy.wcs import WCS
from stingray.fourier import intrinsic_coherence

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "outputs"
SKY_ARCSEC_PER_PIX = 0.05  # XMM sky pixels: 0.05 arcsec (header TCDLT)


def load_params():
    with open(ROOT / "params.yaml") as f:
        return yaml.safe_load(f)


def event_path(obsid: str, expo: str) -> Path:
    return ROOT / "reduction" / "raw" / obsid / f"P{obsid}{expo}PIEVLI0000.FTZ"


def read_events(path: Path):
    with fits.open(path) as hdul:
        hdr = hdul["EVENTS"].header.copy()
        data = hdul["EVENTS"].data
        gti = np.array(
            list(zip(hdul["STDGTI04"].data["START"], hdul["STDGTI04"].data["STOP"])),
            dtype=float,
        )
        cols = {
            name: np.array(data[name])
            for name in ("TIME", "RAWX", "RAWY", "X", "Y", "PI", "FLAG", "PATTERN", "CCDNR")
        }
    return hdr, cols, gti


def make_wcs(hdr) -> WCS:
    w = WCS(naxis=2)
    w.wcs.ctype = [hdr["TCTYP6"], hdr["TCTYP7"]]
    w.wcs.crpix = [float(hdr["TCRPX6"]), float(hdr["TCRPX7"])]
    w.wcs.crval = [float(hdr["TCRVL6"]), float(hdr["TCRVL7"])]
    w.wcs.cdelt = [float(hdr["TCDLT6"]), float(hdr["TCDLT7"])]
    return w


def world_to_sky(wcs: WCS, ra: float, dec: float):
    # FITS 1-based pixel coordinates, matching CRPIX.
    xy = wcs.all_world2pix([[ra, dec]], 1)[0]
    return float(xy[0]), float(xy[1])


def sky_to_world(wcs: WCS, x: float, y: float):
    rd = wcs.all_pix2world([[x, y]], 1)[0]
    return float(rd[0]), float(rd[1])


def gti_length(gti: np.ndarray) -> float:
    if len(gti) == 0:
        return 0.0
    return float(np.sum(gti[:, 1] - gti[:, 0]))


def merge_gti(intervals):
    if not intervals:
        return np.zeros((0, 2), dtype=float)
    iv = sorted((float(a), float(b)) for a, b in intervals if b > a)
    out = [list(iv[0])]
    for a, b in iv[1:]:
        if a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return np.array(out, dtype=float)


def intersect_gti(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    out = []
    i = j = 0
    while i < len(a) and j < len(b):
        start = max(a[i, 0], b[j, 0])
        stop = min(a[i, 1], b[j, 1])
        if stop > start:
            out.append((start, stop))
        if a[i, 1] < b[j, 1]:
            i += 1
        else:
            j += 1
    return np.array(out, dtype=float) if out else np.zeros((0, 2), dtype=float)


def time_in_gti(times: np.ndarray, gti: np.ndarray) -> np.ndarray:
    mask = np.zeros(len(times), dtype=bool)
    for start, stop in gti:
        # Assumption: an event is inside a GTI when START <= TIME <= STOP.
        mask |= (times >= start) & (times <= stop)
    return mask


def overlap_seconds(t0: float, t1: float, gti: np.ndarray) -> float:
    ov = 0.0
    for start, stop in gti:
        ov += max(0.0, min(t1, stop) - max(t0, start))
    return ov


def iterative_centroid(cols, wcs, hdr, radius_arcsec: float):
    m = (
        (cols["FLAG"] == 0)
        & (cols["PATTERN"] <= 4)
        & (cols["PI"] >= 300)
        & (cols["PI"] <= 10000)
    )
    x = cols["X"][m].astype(float)
    y = cols["Y"][m].astype(float)
    cx, cy = world_to_sky(wcs, float(hdr["RA_OBJ"]), float(hdr["DEC_OBJ"]))
    r_pix = radius_arcsec / SKY_ARCSEC_PER_PIX
    n_iter = 0
    for n_iter in range(1, 101):
        d2 = (x - cx) ** 2 + (y - cy) ** 2
        sel = d2 <= r_pix ** 2
        if not np.any(sel):
            raise RuntimeError("centroid selection empty")
        nx = float(np.mean(x[sel]))
        ny = float(np.mean(y[sel]))
        move = math.hypot(nx - cx, ny - cy)
        cx, cy = nx, ny
        if move < 0.001:
            break
    ra, dec = sky_to_world(wcs, cx, cy)
    dra = (ra - float(hdr["RA_OBJ"])) * math.cos(math.radians(float(hdr["DEC_OBJ"])))
    ddec = dec - float(hdr["DEC_OBJ"])
    offset_arcsec = math.hypot(dra, ddec) * 3600.0
    return {
        "x": cx,
        "y": cy,
        "ra": ra,
        "dec": dec,
        "n_iter": n_iter,
        "n_events_last": int(sel.sum()),
        "offset_arcsec": offset_arcsec,
    }


def affine_sky_to_raw(cols):
    m = (cols["FLAG"] == 0) & (cols["CCDNR"] == 4)
    n = int(m.sum())
    k = max(1, n // 300000)
    x = cols["X"][m][::k].astype(float)
    y = cols["Y"][m][::k].astype(float)
    rawx = cols["RAWX"][m][::k].astype(float)
    rawy = cols["RAWY"][m][::k].astype(float)
    a = np.column_stack([np.ones(len(x)), x, y])
    coef_x, *_ = np.linalg.lstsq(a, rawx, rcond=None)
    coef_y, *_ = np.linalg.lstsq(a, rawy, rcond=None)
    pred_x = a @ coef_x
    pred_y = a @ coef_y
    rms = float(np.sqrt(np.mean((pred_x - rawx) ** 2 + (pred_y - rawy) ** 2)))
    return coef_x, coef_y, {"n_fit": n, "k": k, "n_used": int(len(x)), "rms_pix": rms}


def apply_affine(coef_x, coef_y, x, y):
    rawx = coef_x[0] + coef_x[1] * x + coef_x[2] * y
    rawy = coef_y[0] + coef_y[1] * x + coef_y[2] * y
    return rawx, rawy


def invert_affine(coef_x, coef_y, rawx, rawy):
    # Solve [1, x, y] mapping. Use the 2x2 linear part.
    m = np.array([[coef_x[1], coef_x[2]], [coef_y[1], coef_y[2]]], dtype=float)
    rhs = np.array([rawx - coef_x[0], rawy - coef_y[0]], dtype=float)
    x, y = np.linalg.solve(m, rhs)
    return float(x), float(y)


def circle_effective_area(cx, cy, radius_arcsec, coef_x, coef_y, good_pixels):
    # 0.5 arcsec grid covering the circle, mapped to RAW pixels.
    step = 0.5 / SKY_ARCSEC_PER_PIX
    r = radius_arcsec / SKY_ARCSEC_PER_PIX
    xs = np.arange(cx - r, cx + r + 0.5 * step, step)
    ys = np.arange(cy - r, cy + r + 0.5 * step, step)
    xx, yy = np.meshgrid(xs, ys, indexing="xy")
    inside = (xx - cx) ** 2 + (yy - cy) ** 2 < r ** 2
    gx = xx[inside]
    gy = yy[inside]
    rawx, rawy = apply_affine(coef_x, coef_y, gx, gy)
    # Nearest RAW pixel. XMM RAWX/RAWY are integer pixel numbers.
    px = np.rint(rawx).astype(int)
    py = np.rint(rawy).astype(int)
    keys = px.astype(np.int64) * 1000 + py.astype(np.int64)
    good = np.array([k in good_pixels for k in keys], dtype=bool)
    n_in = int(inside.sum())
    n_good = int(good.sum())
    area_arcsec2 = n_good * (0.5 ** 2)
    return {
        "n_grid": n_in,
        "n_good": n_good,
        "area_arcsec2": area_arcsec2,
        "fraction_good": (n_good / n_in) if n_in else 0.0,
    }


def flare_screen(cols, gti, params_flare):
    t0 = float(gti[0, 0])
    t1 = float(gti[-1, 1])
    bin_s = float(params_flare["bin_s"])
    n_bins = int(math.ceil((t1 - t0) / bin_s))
    m = (
        (cols["FLAG"] == 0)
        & (cols["PATTERN"] == int(params_flare["pattern"]))
        & (cols["PI"] >= int(params_flare["pi_min"]))
        & (cols["PI"] <= int(params_flare["pi_max"]))
    )
    times = cols["TIME"][m]
    kept = []
    rates = []
    for i in range(n_bins):
        b0 = t0 + i * bin_s
        b1 = b0 + bin_s
        live = overlap_seconds(b0, b1, gti)
        if live <= 0:
            continue
        counts = int(np.sum((times >= b0) & (times < b1) & time_in_gti(times, gti)))
        rate = counts / live
        rates.append(rate)
        if rate < float(params_flare["threshold_cps"]):
            kept.append((b0, b1))
    flare_bins = merge_gti(kept)
    flare_gti = intersect_gti(gti, flare_bins)
    return flare_gti, {
        "n_bins_with_live": len(rates),
        "n_bins_kept": len(kept),
        "rate_min": float(min(rates)) if rates else None,
        "rate_max": float(max(rates)) if rates else None,
        "flare_gti_ks": gti_length(flare_gti) / 1000.0,
        "std_gti_ks": gti_length(gti) / 1000.0,
    }


def filter_exposure(obsid, expo, params):
    path = event_path(obsid, expo)
    hdr, cols, gti = read_events(path)
    wcs = make_wcs(hdr)
    fpar = params["filter"]
    centroid = iterative_centroid(cols, wcs, hdr, float(fpar["centroid_radius_arcsec"]))
    coef_x, coef_y, fitinfo = affine_sky_to_raw(cols)
    src_rawx, src_rawy = apply_affine(coef_x, coef_y, centroid["x"], centroid["y"])
    bkg_rawx = src_rawx + float(fpar["bkg_drawx"])
    bkg_rawy = src_rawy
    bkg_x, bkg_y = invert_affine(coef_x, coef_y, bkg_rawx, bkg_rawy)

    ccd4_flag0 = (cols["FLAG"] == 0) & (cols["CCDNR"] == 4)
    good_pixels = set(
        (cols["RAWX"][ccd4_flag0].astype(np.int64) * 1000 + cols["RAWY"][ccd4_flag0].astype(np.int64)).tolist()
    )
    src_area = circle_effective_area(
        centroid["x"], centroid["y"], float(fpar["src_radius_arcsec"]), coef_x, coef_y, good_pixels
    )
    bkg_area = circle_effective_area(
        bkg_x, bkg_y, float(fpar["bkg_radius_arcsec"]), coef_x, coef_y, good_pixels
    )
    backrat = src_area["area_arcsec2"] / bkg_area["area_arcsec2"] if bkg_area["area_arcsec2"] else float("nan")

    flare_gti, flare_info = flare_screen(cols, gti, fpar["flare"])

    r_src = float(fpar["src_radius_arcsec"]) / SKY_ARCSEC_PER_PIX
    r_bkg = float(fpar["bkg_radius_arcsec"]) / SKY_ARCSEC_PER_PIX
    keep = (
        (cols["FLAG"] == int(fpar["flag"]))
        & (cols["PATTERN"] <= int(fpar["pattern_keep_max"]))
        & (cols["PI"] >= int(fpar["pi_min"]))
        & (cols["PI"] <= int(fpar["pi_max"]))
        & time_in_gti(cols["TIME"], gti)
        & (cols["CCDNR"] == 4)
    )
    src_sel = keep & (((cols["X"] - centroid["x"]) ** 2 + (cols["Y"] - centroid["y"]) ** 2) < r_src ** 2)
    bkg_sel = keep & (((cols["X"] - bkg_x) ** 2 + (cols["Y"] - bkg_y) ** 2) < r_bkg ** 2)

    src_on_ccd4 = None
    src_circle = ((cols["X"] - centroid["x"]) ** 2 + (cols["Y"] - centroid["y"]) ** 2) < r_src ** 2
    src_circle &= (cols["FLAG"] == 0) & (cols["PATTERN"] <= 4)
    if np.any(src_circle):
        src_on_ccd4 = float(np.mean(cols["CCDNR"][src_circle] == 4))

    rawy_ok = (src_rawy - 8.5 >= 103.0) and (src_rawy + 8.5 <= 199.0)

    summary = {
        "obsid": obsid,
        "expo": expo,
        "n_events": int(len(cols["TIME"])),
        "centroid": centroid,
        "src_rawx": float(src_rawx),
        "src_rawy": float(src_rawy),
        "bkg_rawx": float(bkg_rawx),
        "bkg_rawy": float(bkg_rawy),
        "bkg_x": bkg_x,
        "bkg_y": bkg_y,
        "affine": fitinfo,
        "src_area": src_area,
        "bkg_area": bkg_area,
        "backrat": float(backrat),
        "flare": flare_info,
        "std_gti": gti.tolist(),
        "flare_gti": flare_gti.tolist(),
        "std_gti_ks": gti_length(gti) / 1000.0,
        "net_gti_ks": gti_length(flare_gti) / 1000.0,
        "n_src_kept": int(src_sel.sum()),
        "n_bkg_kept": int(bkg_sel.sum()),
        "src_on_ccd4_fraction": src_on_ccd4,
        "source_circle_fits_lw_rows": bool(rawy_ok),
        "t_first_gti": float(gti[0, 0]),
        "t_last_gti": float(gti[-1, 1]),
    }
    products = {
        "src_time": cols["TIME"][src_sel],
        "src_pi": cols["PI"][src_sel],
        "src_pattern": cols["PATTERN"][src_sel],
        "bkg_time": cols["TIME"][bkg_sel],
        "bkg_pi": cols["PI"][bkg_sel],
        "bkg_pattern": cols["PATTERN"][bkg_sel],
        "gti": gti,
        "flare_gti": flare_gti,
        "backrat": float(backrat),
        "summary": summary,
    }
    return products


def bin_lightcurve(products, bands_kev, pattern_max, dt):
    gti = products["gti"]
    flare = products["flare_gti"]
    t0 = float(gti[0, 0])
    t1 = float(gti[-1, 1])
    n = int(math.floor((t1 - t0) / dt))
    t_start = t0 + np.arange(n) * dt
    t_stop = t_start + dt
    t_mid = t_start + 0.5 * dt
    frac = np.array([overlap_seconds(a, b, gti) / dt for a, b in zip(t_start, t_stop)])
    in_flare = np.array([overlap_seconds(a, b, flare) / dt for a, b in zip(t_start, t_stop)])

    def counts(times, pi, pattern, lo, hi):
        m = (pattern <= pattern_max) & (pi >= lo) & (pi < hi)
        tt = times[m]
        idx = np.floor((tt - t0) / dt).astype(int)
        ok = (idx >= 0) & (idx < n)
        c = np.bincount(idx[ok], minlength=n).astype(float)
        return c

    soft_lo, soft_hi = [v * 1000.0 for v in bands_kev["soft"]]
    hard_lo, hard_hi = [v * 1000.0 for v in bands_kev["hard"]]
    lc = {
        "t_mid": t_mid,
        "t_start": t_start,
        "dt": dt,
        "fracexp": frac,
        "in_flaregti": in_flare,
        "src_soft": counts(products["src_time"], products["src_pi"], products["src_pattern"], soft_lo, soft_hi),
        "bkg_soft": counts(products["bkg_time"], products["bkg_pi"], products["bkg_pattern"], soft_lo, soft_hi),
        "src_hard": counts(products["src_time"], products["src_pi"], products["src_pattern"], hard_lo, hard_hi),
        "bkg_hard": counts(products["bkg_time"], products["bkg_pi"], products["bkg_pattern"], hard_lo, hard_hi),
        "backrat": products["backrat"],
        "n_bins": n,
        "t0": t0,
        "t1": t1,
    }
    return lc


def gap_mask(fracexp):
    return fracexp < 1.0


def valid_window_mask(fracexp, max_gap_bins):
    """Bins that may belong to a timing window: gap runs longer than max, or edge gaps, break stretches."""
    n = len(fracexp)
    gap = gap_mask(fracexp)
    valid = np.ones(n, dtype=bool)
    i = 0
    while i < n:
        if not gap[i]:
            i += 1
            continue
        j = i
        while j < n and gap[j]:
            j += 1
        run = j - i
        left_ok = i > 0 and (not gap[i - 1])
        right_ok = j < n and (not gap[j])
        if run > max_gap_bins or (not left_ok) or (not right_ok):
            valid[i:j] = False
        i = j
    # A stretch used for windows should start and end on fully exposed bins.
    return valid


def choose_window(lc, segment_s, max_gap_fill_s):
    dt = lc["dt"]
    n_win = int(round(segment_s / dt))
    max_gap_bins = int(round(max_gap_fill_s / dt))
    valid = valid_window_mask(lc["fracexp"], max_gap_bins)
    n = lc["n_bins"]
    best = None
    i = 0
    while i < n:
        if not valid[i]:
            i += 1
            continue
        j = i
        while j < n and valid[j]:
            j += 1
        # stretch [i, j)
        if j - i >= n_win:
            for s in range(i, j - n_win + 1):
                outside = float(np.sum(dt * (1.0 - lc["in_flaregti"][s : s + n_win])))
                cand = (outside, s)  # earliest if tied
                if best is None or cand < best:
                    best = cand
        i = j
    if best is None:
        raise RuntimeError("no 100 ks window found")
    outside, s = best
    return {
        "start_bin": int(s),
        "n_bins": n_win,
        "t_start": float(lc["t_start"][s]),
        "t_stop": float(lc["t_start"][s] + n_win * dt),
        "time_outside_flare_s": outside,
        "n_gap_bins": int(np.sum(gap_mask(lc["fracexp"][s : s + n_win]))),
    }


def fill_gaps(net, fracexp):
    gap = gap_mask(fracexp)
    good = ~gap
    if not np.any(good):
        raise RuntimeError("no fully exposed bins")
    x = np.arange(len(net))
    filled = net.copy()
    filled[gap] = np.interp(x[gap], x[good], net[good])
    return filled


def prepare_segment(lc, window, background_subtract):
    s = window["start_bin"]
    n = window["n_bins"]
    sl = slice(s, s + n)
    br = lc["backrat"]
    if background_subtract:
        soft = lc["src_soft"][sl] - br * lc["bkg_soft"][sl]
        hard = lc["src_hard"][sl] - br * lc["bkg_hard"][sl]
        var_soft = lc["src_soft"][sl] + (br ** 2) * lc["bkg_soft"][sl]
        var_hard = lc["src_hard"][sl] + (br ** 2) * lc["bkg_hard"][sl]
    else:
        soft = lc["src_soft"][sl].copy()
        hard = lc["src_hard"][sl].copy()
        var_soft = lc["src_soft"][sl].copy()
        var_hard = lc["src_hard"][sl].copy()
    frac = lc["fracexp"][sl]
    good = frac >= 1.0
    soft_f = fill_gaps(soft, frac)
    hard_f = fill_gaps(hard, frac)
    noise_soft = float(np.mean(var_soft[good]) * n)
    noise_hard = float(np.mean(var_hard[good]) * n)
    return soft_f, hard_f, noise_soft, noise_hard


def frequency_edges(f_min, f_max, factor):
    edges = [f_min * (1.0 - 1e-9)]
    while edges[-1] < f_max:
        edges.append(edges[-1] * factor)
        if len(edges) > 10000:
            raise RuntimeError("frequency edges did not terminate")
    return np.array(edges, dtype=float)


def lag_spectrum(segments, dt, freq_bin_factor):
    """segments: list of (soft, hard, noise_soft, noise_hard)."""
    n = len(segments[0][0])
    freqs = np.fft.rfftfreq(n, d=dt)
    # drop zero and Nyquist; keep j = 1 .. n/2 - 1
    use = (freqs > 0) & (freqs < 0.5 / dt - 1e-15)
    freqs_u = freqs[use]
    cs = []
    ps = []
    ph = []
    noise_s = []
    noise_h = []
    for soft, hard, ns, nh in segments:
        s = soft - np.mean(soft)
        h = hard - np.mean(hard)
        S = np.fft.rfft(s)[use]
        H = np.fft.rfft(h)[use]
        cs.append(np.conjugate(H) * S)
        ps.append(np.abs(S) ** 2)
        ph.append(np.abs(H) ** 2)
        noise_s.append(ns)
        noise_h.append(nh)
    C = np.mean(cs, axis=0)
    P_s = np.mean(ps, axis=0)
    P_h = np.mean(ph, axis=0)
    N_s = float(np.mean(noise_s))
    N_h = float(np.mean(noise_h))

    edges = frequency_edges(freqs_u[0], freqs_u[-1], freq_bin_factor)
    rows = []
    n_seg = len(segments)
    for i in range(len(edges) - 1):
        flo, fhi = edges[i], edges[i + 1]
        inbin = (freqs_u >= flo) & (freqs_u < fhi)
        m = int(np.sum(inbin))
        if m == 0:
            continue
        Cb = np.mean(C[inbin])
        Psb = np.mean(P_s[inbin])
        Phb = np.mean(P_h[inbin])
        f_mean = float(np.mean(freqs_u[inbin]))
        phase = float(np.angle(Cb))
        lag = phase / (2.0 * math.pi * f_mean)
        raw_coh = float((np.abs(Cb) ** 2) / (Psb * Phb)) if (Psb > 0 and Phb > 0) else float("nan")
        K = n_seg * m
        if raw_coh > 0 and np.isfinite(raw_coh) and raw_coh < 1.0:
            phase_err = math.sqrt((1.0 - raw_coh) / (2.0 * raw_coh * K))
            lag_err = phase_err / (2.0 * math.pi * f_mean)
        elif raw_coh >= 1.0:
            phase_err = 0.0
            lag_err = 0.0
        else:
            phase_err = float("nan")
            lag_err = float("nan")
        ic, ic_err = intrinsic_coherence(
            Cb, Psb, Phb, N_s, N_h, K, return_uncertainty=True, adjust_bias=False
        )
        ic = float(np.asarray(ic).reshape(-1)[0])
        ic_err = float(np.asarray(ic_err).reshape(-1)[0])
        reliable = bool(np.isfinite(ic) and K >= 30)
        rows.append(
            {
                "f_lo_hz": float(flo),
                "f_hi_hz": float(fhi),
                "f_mean_hz": f_mean,
                "n_freq": m,
                "K": K,
                "lag_s": lag,
                "lag_err_s": lag_err,
                "phase_rad": phase,
                "phase_err_rad": phase_err,
                "raw_coherence": raw_coh,
                "intrinsic_coherence": ic,
                "intrinsic_coherence_err": ic_err,
                "reliable": int(reliable),
                "cross_real": float(np.real(Cb)),
                "cross_imag": float(np.imag(Cb)),
                "power_soft": float(Psb),
                "power_hard": float(Phb),
            }
        )
    unbinned = {
        "freq_hz": freqs_u,
        "C": C,
        "P_soft": P_s,
        "P_hard": P_h,
        "N_soft": N_s,
        "N_hard": N_h,
    }
    return rows, unbinned


def weighted_mean(rows, f_lo, f_hi, require_reliable=True):
    lags = []
    errs = []
    used = []
    for r in rows:
        if not (f_lo <= r["f_mean_hz"] < f_hi):
            continue
        if require_reliable and not r["reliable"]:
            continue
        if not (np.isfinite(r["lag_s"]) and np.isfinite(r["lag_err_s"]) and r["lag_err_s"] > 0):
            continue
        lags.append(r["lag_s"])
        errs.append(r["lag_err_s"])
        used.append(r["f_mean_hz"])
    if not lags:
        return {"mean_s": None, "err_s": None, "n": 0, "f_mean_hz": used}
    lags = np.array(lags)
    errs = np.array(errs)
    w = 1.0 / errs ** 2
    mean = float(np.sum(w * lags) / np.sum(w))
    err = float(np.sqrt(1.0 / np.sum(w)))
    return {"mean_s": mean, "err_s": err, "n": int(len(lags)), "f_mean_hz": used}


def write_lag_csv(path: Path, rows, comment_lines):
    cols = [
        "f_lo_hz",
        "f_hi_hz",
        "f_mean_hz",
        "n_freq",
        "K",
        "lag_s",
        "lag_err_s",
        "raw_coherence",
        "intrinsic_coherence",
        "reliable",
    ]
    with open(path, "w", newline="\n") as f:
        for line in comment_lines:
            f.write("# " + line + "\n")
        f.write(",".join(cols) + "\n")
        for r in rows:
            vals = []
            for c in cols:
                v = r[c]
                if isinstance(v, float):
                    vals.append(f"{v:.6g}")
                else:
                    vals.append(str(v))
            f.write(",".join(vals) + "\n")


def self_test():
    rng = np.random.default_rng(2009)
    dt = 10.0
    n = 10000
    delay_bins = 3  # 30 s
    segs = []
    for _ in range(4):
        soft = rng.normal(100.0, 10.0, size=n + delay_bins)
        hard = np.empty_like(soft)
        hard[delay_bins:] = soft[:-delay_bins]
        hard[:delay_bins] = rng.normal(100.0, 10.0, size=delay_bins)
        segs.append((soft[delay_bins:], hard[delay_bins:], n * 100.0, n * 100.0))
    rows, _ = lag_spectrum(segs, dt, 1.4)
    lags = [r["lag_s"] for r in rows if 1e-4 <= r["f_mean_hz"] <= 3e-3]
    median = float(np.median(lags))
    return {"median_lag_s": median, "n_bins": len(lags), "passed": abs(median - 30.0) <= 1.0}


def run_bands(filtered, included, params, bands_kev, pattern_max, label):
    dt = float(params["lightcurves"]["dt_s"])
    lcs = []
    windows = []
    segments = []
    lc_summaries = []
    for exp in included:
        key = (exp["obsid"], exp["expo"])
        lc = bin_lightcurve(filtered[key], bands_kev, pattern_max, dt)
        win = choose_window(lc, float(params["lags"]["segment_s"]), float(params["lags"]["max_gap_fill_s"]))
        seg = prepare_segment(lc, win, bool(params["lags"]["background_subtract"]))
        lcs.append(lc)
        windows.append({"obsid": exp["obsid"], "expo": exp["expo"], **win})
        segments.append(seg)
        lc_summaries.append(
            {
                "obsid": exp["obsid"],
                "expo": exp["expo"],
                "n_bins": lc["n_bins"],
                "src_soft_counts": float(np.sum(lc["src_soft"])),
                "src_hard_counts": float(np.sum(lc["src_hard"])),
                "bkg_soft_counts": float(np.sum(lc["bkg_soft"])),
                "bkg_hard_counts": float(np.sum(lc["bkg_hard"])),
                "backrat": lc["backrat"],
            }
        )
    rows, unbinned = lag_spectrum(segments, dt, float(params["lags"]["freq_bin_factor"]))
    mean = weighted_mean(rows, 7.0e-4, 5.0e-3, require_reliable=True)
    return {
        "label": label,
        "bands_kev": bands_kev,
        "pattern_max": pattern_max,
        "lightcurves": lc_summaries,
        "windows": windows,
        "n_bins_spectrum": len(rows),
        "n_reliable": int(sum(r["reliable"] for r in rows)),
        "high_freq_mean_lag": mean,
        "noise_soft": unbinned["N_soft"],
        "noise_hard": unbinned["N_hard"],
        "rows": rows,
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    params = load_params()
    exposures = params["exposures"]
    print("Self-test...")
    st = self_test()
    print("  self-test", st)

    filtered = {}
    filter_summaries = []
    for exp in exposures:
        print(f"Filter {exp['obsid']} {exp['expo']} ...")
        prod = filter_exposure(exp["obsid"], exp["expo"], params)
        filtered[(exp["obsid"], exp["expo"])] = prod
        filter_summaries.append(prod["summary"])
        print(
            f"  centroid offset {prod['summary']['centroid']['offset_arcsec']:.4f} arcsec; "
            f"BACKRAT {prod['summary']['backrat']:.6f}; "
            f"net GTI {prod['summary']['net_gti_ks']:.6f} ks"
        )

    included = [e for e in exposures if e["include"]]
    r3_ks = float(sum(filtered[(e["obsid"], e["expo"])]["summary"]["net_gti_ks"] for e in included))
    print(f"R3 net exposure: {r3_ks:.6f} ks")

    print("R1 bands...")
    r1 = run_bands(
        filtered,
        included,
        params,
        params["lightcurves"]["bands_kev"],
        int(params["lightcurves"]["pattern_max"]),
        "R1",
    )
    print("  R1 mean", r1["high_freq_mean_lag"], "reliable", r1["n_reliable"], "/", r1["n_bins_spectrum"])

    print("R2 bands...")
    r2 = run_bands(
        filtered,
        included,
        params,
        params["r2"]["bands_kev"],
        int(params["lightcurves"]["pattern_max"]),
        "R2",
    )
    print("  R2 mean", r2["high_freq_mean_lag"], "reliable", r2["n_reliable"], "/", r2["n_bins_spectrum"])

    write_lag_csv(
        OUT / "r1_lag_frequency.csv",
        r1["rows"],
        [
            "Independent re-derivation of R1",
            "lag > 0: hard (1-4 keV) lags soft (0.3-1 keV); lag < 0: soft lags hard",
        ],
    )
    write_lag_csv(
        OUT / "r2_lag_frequency.csv",
        r2["rows"],
        [
            "Independent re-derivation of R2",
            "lag > 0: hard (3-7 keV) lags soft (0.5-1 keV); lag < 0: soft lags hard",
        ],
    )
    with open(OUT / "r1_lag_frequency.json", "w") as f:
        json.dump(r1["rows"], f, indent=2)
        f.write("\n")
    with open(OUT / "r2_lag_frequency.json", "w") as f:
        json.dump(r2["rows"], f, indent=2)
        f.write("\n")

    def strip_rows(block):
        out = dict(block)
        out.pop("rows")
        return out

    summary = {
        "self_test": st,
        "R3": {
            "gti_total_ks": r3_ks,
            "definition": "sum of CCD-4 standard GTIs intersected with flare-screen GTIs over the four included exposures, before 100 ks windows, without live-time scaling",
            "per_exposure_ks": {
                f"{e['obsid']}_{e['expo']}": filtered[(e["obsid"], e["expo"])]["summary"]["net_gti_ks"]
                for e in included
            },
        },
        "R1": strip_rows(r1),
        "R2": strip_rows(r2),
        "filter": filter_summaries,
        "libraries": {
            "numpy": np.__version__,
            "astropy": __import__("astropy").__version__,
            "stingray": __import__("stingray").__version__,
        },
    }
    with open(OUT / "summary.json", "w") as f:
        json.dump(summary, f, indent=2)
        f.write("\n")
    print("Wrote", OUT)


if __name__ == "__main__":
    main()
