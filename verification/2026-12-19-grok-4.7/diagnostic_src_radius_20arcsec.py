#!/usr/bin/env python3
"""LABELLED DIAGNOSTIC, not the phase-1 result.

Re-runs the independent re-derivation with the source circle set to 20 arcsec,
which is what reduction/filter/filter.py actually uses (`rs = centroid_radius_arcsec`).
The written method and params.yaml say 35 arcsec. This file shows the effect of that
code/record mismatch. It does not replace the phase-1 outputs.
"""
from __future__ import annotations

import json
from pathlib import Path

import rederive

HERE = Path(__file__).resolve().parent
OUT = HERE / "outputs" / "diagnostic_src_radius_20arcsec"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    params = rederive.load_params()
    params["filter"]["src_radius_arcsec"] = 20  # the radius filter.py actually applies
    exposures = params["exposures"]
    filtered = {}
    for exp in exposures:
        print(f"Filter {exp['obsid']} {exp['expo']} with 20 arcsec source circle ...")
        filtered[(exp["obsid"], exp["expo"])] = rederive.filter_exposure(exp["obsid"], exp["expo"], params)
        s = filtered[(exp["obsid"], exp["expo"])]["summary"]
        print(f"  BACKRAT {s['backrat']:.6f} src_area {s['src_area']['area_arcsec2']:.3f}")

    included = [e for e in exposures if e["include"]]
    r3 = float(sum(filtered[(e["obsid"], e["expo"])]["summary"]["net_gti_ks"] for e in included))
    r1 = rederive.run_bands(
        filtered, included, params, params["lightcurves"]["bands_kev"],
        int(params["lightcurves"]["pattern_max"]), "R1-diagnostic-20arcsec",
    )
    r2 = rederive.run_bands(
        filtered, included, params, params["r2"]["bands_kev"],
        int(params["lightcurves"]["pattern_max"]), "R2-diagnostic-20arcsec",
    )
    summary = {
        "note": "DIAGNOSTIC ONLY. Source radius forced to 20 arcsec to match filter.py, not the written 35 arcsec.",
        "R3_ks": r3,
        "R1_mean": r1["high_freq_mean_lag"],
        "R2_mean": r2["high_freq_mean_lag"],
        "backrat": {
            f"{e['obsid']}_{e['expo']}": filtered[(e["obsid"], e["expo"])]["summary"]["backrat"]
            for e in exposures
        },
        "src_area": {
            f"{e['obsid']}_{e['expo']}": filtered[(e["obsid"], e["expo"])]["summary"]["src_area"]
            for e in exposures
        },
        "r1_lightcurves": r1["lightcurves"],
        "r2_lightcurves": r2["lightcurves"],
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    rederive.write_lag_csv(OUT / "r1_lag_frequency.csv", r1["rows"], ["DIAGNOSTIC 20 arcsec source radius"])
    rederive.write_lag_csv(OUT / "r2_lag_frequency.csv", r2["rows"], ["DIAGNOSTIC 20 arcsec source radius"])
    print("R3", r3)
    print("R1", r1["high_freq_mean_lag"])
    print("R2", r2["high_freq_mean_lag"])


if __name__ == "__main__":
    main()
