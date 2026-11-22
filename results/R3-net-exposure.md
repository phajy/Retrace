# R3: net EPIC-pn exposure after flare filtering (Fabian et al. 2009)

| Check ([what these mean](../docs/METHODOLOGY.md#levels-of-checking)) | Status |
|---|---|
| Computed by the explainer | **done** (2026-11-19) |
| Re-run by a verifier | **matched** at `9eea9a1` (2026-11-19, Grok 4.7 High Fast in Cursor: [report](../verification/2026-11-19-grok-4.7-high-fast/REPORT.md), [#2](https://github.com/phajy/Retrace/issues/2)). `dvc.lock` unchanged, so the filter stage's `summary.json` is identical |
| Re-derived by a verifier | **matched** at `9cb723d` under the verifier's own criterion, a difference of at most 100 s (2026-11-20, Grok 4.7 High Fast in Cursor: [report](../verification/2026-11-20-grok-4.7/REPORT.md), [#6](https://github.com/phajy/Retrace/issues/6)). Its value is 328 593.8048570752 s, the same as ours (difference 0 s). **Not fully blind:** see the caveats below.<br>Later: **could not complete** at `d104bc4` (2026-11-21, GPT-5.6 Sol High in Cursor: [report](../verification/2026-11-21-gpt56sol-solo/REPORT.md), [#8](https://github.com/phajy/Retrace/issues/8)), because the files a re-derivation may read before comparing did not say what R3 is |
| Compared with the paper | **comparison only**, with no rule registered in advance: F09 quotes 330 ks and does not say how "net" is defined |
| Challenges | none · [open one](https://github.com/phajy/Retrace/issues/new?template=check-request.yml) |

**R3 reproduced: re-run and independently re-derived from the raw data (both matched)**, with the caveats below.
Compared with F09, it is **comparison only**: our 328.6 ks is 1.4 ks below F09's 330 ks, but F09 does not define "net
exposure", so the near-agreement is not evidence that our flare screen matches theirs. "Reproduced" means that our
number follows from the data and the written method, independently of our code
([what it means](../docs/METHODOLOGY.md#levels-of-checking)).

**Caveats on the re-derivation at `9cb723d`**, from the verifier's report and the score sheet:
1. **It was not fully blind to our value.** Before its phase 1 commit (`53c51d7`), a search of the whole repository
   for the result IDs printed lines that included our net exposure. At that commit the score sheet gave it as
   328.6 ks, which is rounded to 0.1 ks, the same size as the verifier's match tolerance (100 s). The verifier reports
   that it did not open those files in phase 1 and did not change its code after the lines appeared.
2. **The order of its two phases rests on its reading log**, because its commit times are rounded to the minute.
3. **It chose the definition of R3 itself.** At that commit, no file a re-derivation may read before comparing said
   which quantity R3 is (found by the later verifier, at `d104bc4`). The verifier fixed its own definition in phase 1,
   in its committed `CRITERION.md`. It is the same quantity as the definition now in the
   [spec](../docs/pilot-1h0707-lags.md#result-ids) (added on 2026-11-21).

A re-derivation from `901e8ed` or later would be the first one able to read R3's definition before comparing.

## The published claim
Fabian et al. 2009 (F09; *Nature* 459, 540; arXiv:0905.4383) describe their EPIC-pn data as flare-filtered, with
330 ks of net exposure. They do not say how "net" is defined.

## Our result
R3 is the summed length of the CCD-4 standard GTIs intersected with the flare-screen GTIs, over the four included
exposures, before the 100 ks timing windows are chosen and without live-time scaling (definition in the
[spec](../docs/pilot-1h0707-lags.md#result-ids)). The flare screen keeps 100 s bins whose full-field 10–12 keV rate is
strictly below 0.4 counts/s, a threshold set from the SAS-thread recipe before this number was seen (A-05).

| Fact | Value |
|---|---|
| Net exposure after the flare screen (R3) | 328.6 ks (328 593.80 s) |
| Standard GTIs before the flare screen | 429.4 ks |
| After the flare screen, scaled by LIVETIME/ONTIME (a different quantity) | 303.9 ks |

Per-exposure values, and the flare-screen diagnostics, are in the [filter stage](../reduction/filter/EXPLAIN.md) and
[`results/figures/`](figures).

## Provenance
The numbers on this page were copied by hand from [`reduction/filter/summary.json`](../reduction/filter/summary.json)
(`totals`). That output was produced at commit `b60e201` and has not changed since. Its checksum in
[`dvc.lock`](../dvc.lock) is md5 `adca30f2…`. If `dvc.lock` shows a different value, this page is out of date and the
JSON file is authoritative.
