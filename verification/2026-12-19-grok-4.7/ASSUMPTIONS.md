# Assumptions made in the re-derivation

Where the written record left a choice open, these are the choices used. They were fixed before any comparison with the explainer's outputs.

1. **GTI membership.** An event is inside a GTI when `START <= TIME <= STOP`. Partial 10 s and 100 s bins use the length of the interval intersection.
2. **Sky coordinates.** Event `X` and `Y` are treated as FITS 1-based sky pixels. RA/Dec to sky uses the EVENTS TAN keywords (`TCTYP6/7`, `TCRPX6/7`, `TCRVL6/7`, `TCDLT6/7`) with origin 1. One pixel is 0.05 arcsec.
3. **Centroid sample.** All CCDs, not only CCD 4, with the cuts in `reduction/filter/EXPLAIN.md`. The source is then required to lie on CCD 4.
4. **Circle membership.** Distance is Euclidean in sky pixels. An event is inside when distance is strictly less than 35 arcsec, as the filter explanation states.
5. **Kept events for light curves.** After the filter cuts, only CCD 4 events are kept, because the source and background circles are on CCD 4.
6. **RAW pixel lookup.** Sky positions are mapped with the affine fit, then rounded to the nearest integer RAWX/RAWY. The good-pixel mask is the set of CCD-4 pixels that recorded any FLAG == 0 event.
7. **Effective-area grid.** A 0.5 arcsec grid covering the circle, points with distance strictly less than 35 arcsec. Area is `n_good * 0.5^2` arcsec^2. `BACKRAT` is source area divided by background area.
8. **Background centre.** Source RAW position from the affine map of the centroid; background at `(RAWX - 25, RAWY)`; that RAW point is mapped back to sky with the inverse affine transform.
9. **Flare bins.** Bins start at the first CCD-4 standard GTI start. The last bin is the first 100 s bin that reaches or passes the last GTI stop. Counts are events with times in `[bin_start, bin_end)` that also lie in the CCD-4 GTIs. Rate uses the live time inside those GTIs. Kept bins have rate strictly below 0.4 c/s. Flare GTIs are the kept bin intervals intersected with the CCD-4 standard GTIs.
10. **Light-curve bins.** Bin `i` is `[t0 + i*dt, t0 + (i+1)*dt)`. An event at the right edge of the last bin is outside the grid.
11. **Window search.** Candidate windows are 10 000 consecutive 10 s bins on the light-curve grid. A window is allowed only inside a stretch whose gap runs are at most 20 bins and have fully exposed bins on both sides. The score is the integrated time in the window that is outside the flare GTIs, using `IN_FLAREGTI`. The earliest start wins a tie.
12. **Gap fill.** `numpy.interp` on bin index, using fully exposed bins (`FRACEXP >= 1`).
13. **Cross spectrum.** Mean-subtract each 100 ks segment, unnormalised `numpy.fft.rfft`, `C = conj(H) * S`, average over the four segments, then average over Fourier frequencies in each geometric bin. Lag = `arg(C) / (2 π f_mean)`.
14. **Noise level.** For each window and band, mean per-bin variance of fully exposed bins times 10 000, then average over the four windows. Variance is `src + BACKRAT^2 * bkg`.
15. **Lag error.** Nowak et al. 1999 eq. 16 with raw coherence. If raw coherence is `>= 1`, the error is stored as 0 and the bin is not used in a weighted mean.
16. **Intrinsic coherence.** `stingray.fourier.intrinsic_coherence(..., adjust_bias=False)`. A bin is reliable if that value is finite and `K >= 30`.
17. **R1/R2 summary frequency.** A bin enters the high-frequency mean when its `f_mean_hz` is in `[7e-4, 5e-3)`.
18. **PNU027.** Processed in the filter step and excluded from R1, R2 and R3, following `params.yaml` `include: false`.
19. **FBKTSR files.** Copied and checksummed. The filter explanation builds the flare screen from the event lists, and `dvc.yaml` lists only the PIEVLI files as filter inputs, so the FBKTSR files were not used in the re-derivation.
20. **Large Window row check.** The 8.5-pixel fit test was recorded. The analysis continued even where `RAWY + 8.5 > 199`, because the written method does not say to stop or how to clip.
