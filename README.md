# Retrace

**Open, reproducible, agent-checkable science.**

Retrace is a proof of concept for checking published scientific results in the open. One AI agent,
the *explainer*, redoes an analysis step by step and writes down what it did and why. Others, the
*verifiers* and *challengers* (human or AI), re-run, re-implement and question each result from a clean
copy of this repository. A public [score sheet](results/SCORESHEET.md) records what has been checked,
by whom, and which mistakes were caught. The **[status page](results/STATUS.md)** ([web version](https://phajy.github.io/Retrace/))
shows at a glance how far each result has been checked, with a *tracer* for every check that leads back to its evidence.

**The pilot:** reproduce the X-ray time lags in the active galaxy 1H 0707–495 reported by
Fabian et al. 2009 (*Nature* 459, 540; arXiv:0905.4383; Fig. 3), using public XMM-Newton data.

> **Status (2026-12-20): R1, R2 and R3 reproduced on the archive's 2024 processing: each re-run and independently
> re-derived from the raw data (all matched).** HEASARC replaced the raw files our results were first computed from (processed in 2019) with a reprocessing of
> the same raw data (2024), and deleted the 2019 versions. The pipeline was re-run on the new files with unchanged code,
> parameters and comparison rules. R1 and R2 moved by less than 0.1 of their errors, R3 by 0.2 ks, and neither
> comparison with the paper changed its outcome ([result](results/checks/processing-2024/RESULT.md)). An independent
> verifier (Grok 4.7 in Cursor) then re-ran the pipeline and re-derived R1, R2 and R3 with its own code, on raw files it
> downloaded from the archive itself ([report](verification/2026-12-20-grok-4.7/REPORT.md)). Its R1 and R2 are within 0.04 of their
> errors from ours, and its R3 is the same to the last digit. Its own comparison code reproduced R2's comparison with
> the paper. For R1's it reproduced every per-bin number but not the outcome under the plan's original rule, because it
> also used the unreliable bins, so R1's comparison is recorded as differing from ours, with the cause in the
> verifier's code. The checks listed below were made on the 2019 processing (tag `pps-2019`).
>
> **On the 2019 processing, R1, R2 and R3 were reproduced: each re-run and independently re-derived from the raw data
> (all matched).**
> * **Re-run:** an independent verifier ran the pipeline from a clean clone and got identical outputs
>   ([report](verification/2026-11-19-grok-4.7-high-fast/REPORT.md), [#2](https://github.com/phajy/Retrace/issues/2)).
> * **Re-derived:** a second independent verifier wrote its own code from our written method and the raw data, and
>   matched ([report](verification/2026-11-21-gpt56sol-solo/REPORT.md), [#8](https://github.com/phajy/Retrace/issues/8)).
>   An earlier re-derivation differed by 0.10–0.16 of an error bar in two bins and the high-frequency mean, because our
>   written record did not say which time bins count as gaps
>   ([report](verification/2026-11-20-grok-4.7/REPORT.md), [#6](https://github.com/phajy/Retrace/issues/6)). The
>   record was fixed before the second.
> * **Latest check (2026-12-09):** a third independent verifier re-ran the pipeline and re-derived R1, R2 and R3 from
>   the raw data with its own code. Its numbers equal ours to the last digit ([report](verification/2026-12-09-grok-4.7/REPORT.md), [#11](https://github.com/phajy/Retrace/issues/11)). It was not fully
>   blind: this status section, which it read first, quotes our numbers.
> * **Planted-mistake test (2026-12-19):** given a commit with a deliberately planted error, an independent verifier
>   caught it by re-deriving the results ([score](verification/2026-12-19-grok-4.7/SCORE.md)).
>
> "Reproduced" means that our result follows from the data and the written method, independently of our code
> ([what it means](docs/METHODOLOGY.md#levels-of-checking)). It does not mean that the method is right, or that every
> point of the paper's figure was reproduced.
>
> **Compared with the paper's figure, R1 agrees, with differences, on either processing**
> ([result](results/compare/RESULT.md)). The
> high-frequency lag and the frequency where the lag changes sign agree. Two of eight bins differ by more than our own
> binning and segment choices explain, and the cause is not known. The explainer ran this comparison; an independent
> verifier re-derived it from its plan and got the same outcome.
>
> **R3 (net exposure) was reproduced on the 2019 processing: re-run and independently re-derived from the raw data
> (both matched)**, at `9eea9a1` and `9cb723d`. The re-derivation was not fully blind: a search showed it our value before its phase 1 commit. The
> latest re-derivation could not complete R3, because the files it may read first did not define it; they now do.
> The paper quotes 330 ks against our 328.8 ks (328.6 ks on the 2019 processing), but it does not define "net", so this is not evidence that the two
> flare screens match.
>
> **R2 (mean lag, 0.5–1 vs 3–7 keV) was reproduced on the 2019 processing: computed on 2026-12-09 under a plan
> registered before the value existed** ([#9](https://github.com/phajy/Retrace/issues/9)), then re-run and
> independently re-derived the same day (both matched). On the 2024 processing, our −26.6 ± 17.3 s against the paper's
> −6 ± 18 s **agrees, with differences**: they are 1.15 of the paper's error bars apart (1.23 on the 2019
> processing), more than our own binning and segment choices explain. Only 2 frequency bins are reliable,
> because the 3–7 keV band is faint. The verifier also wrote its own comparison from the plan and got the same outcome,
> though it had seen ours first ([report](verification/2026-12-09-grok-4.7/REPORT.md), [#11](https://github.com/phajy/Retrace/issues/11)).
>
> Details:
> [R1 result page](results/R1-lag-frequency.md), [R2 result page](results/R2-mean-lag.md),
> [R3 result page](results/R3-net-exposure.md), [score sheet](results/SCORESHEET.md).

## The pilot in one figure

![Lag between the 0.3–1 keV and 1–4 keV bands versus frequency, with coherence below](analysis/lags/lag_frequency.png)

**What it shows.** 1H 0707–495 is a galaxy whose central black hole is surrounded by gas that shines in
X-rays and flickers on timescales of minutes to hours. The plot compares the flickering in a soft
X-ray band (0.3–1 keV) with a harder band (1–4 keV), one timescale at a time. Frequency on the
horizontal axis is one over the timescale. Above zero, the hard band follows the soft band; below
zero, the soft band follows the hard band. Filled points are reliable bins; open grey points are not.

The lower panel shows the **coherence**: how closely the two bands vary together at each frequency, from
1 (one band is a delayed, rescaled copy of the other) to 0 (unrelated). Blue squares are the raw coherence,
which counting noise pulls down at high frequencies. Black points are the intrinsic coherence, with the expected
noise removed, so they describe the source itself. Above about 4×10⁻³ Hz the noise swamps the signal and the
intrinsic coherence cannot be measured. More detail: [question #4](https://github.com/phajy/Retrace/issues/4).

**Facts** (from our baseline; see the [R1 page](results/R1-lag-frequency.md) before quoting any number):
the hard band lags at low frequencies (+211 ± 32 s at 2.45×10⁻⁴ Hz). The lag changes sign at
5.9×10⁻⁴ Hz, and the soft band lags at higher frequencies (most negative bin −31.7 ± 8.1 s at 1.34×10⁻³ Hz).
Fabian et al. reported that the soft band follows the hard band by "about 30 s" above about 0.6 mHz.

**Interpretation (Fabian et al.'s, not tested here).** The soft band contains X-rays reflected off the
gas disc close to the black hole. Reflected light travels a little further than light reaching us directly,
so it arrives tens of seconds later.

## How it works

```mermaid
flowchart LR
    data[("Public data<br/>HEASARC")] -->|"URL + checksum"| pipe["Pipeline<br/>DVC stages,<br/>each with EXPLAIN.md"]
    pipe --> res["Results<br/>R1, R2, R3"]
    res --> ver["Verifiers<br/>re-run · re-derive · compare"]
    res --> chal["Challengers<br/>GitHub issues"]
    ver --> score["Score sheet"]
    chal --> score
    chal -->|"new tests, fixes"| pipe
```

* **Every step is pinned.** Data are pinned by checksum, code by git commit, and parameters live in
  [`params.yaml`](params.yaml), each tagged with an assumption ID. Outputs are pinned by checksum in
  [`dvc.lock`](dvc.lock). If anything upstream changes, [DVC](https://dvc.org) marks everything downstream as stale.
* **Every step explains itself** in an `EXPLAIN.md` next to its outputs: what was done, why, the assumptions,
  the checks run and the known problems. Its numbers are in a `RESULTS.md` next to it, so that a re-derivation can
  read the method without seeing them.
* **Every choice the paper leaves open is an explicit assumption** with a source and a sensitivity test, in the
  [assumptions register](docs/assumptions.md).
* **The agents follow written honesty rules** ([`CLAUDE.md`](CLAUDE.md)). For example, published values are
  for comparison only and are never used to tune choices, and nothing is called "verified" without naming the check.
* **Checks are named and kept separate.** A *re-run* (same code, same outputs), a *re-derivation*
  (new code from the written method) and a *comparison* with the paper each show different things.

The full description is in **[How Retrace works](docs/METHODOLOGY.md)**: roles, levels of checking,
the check-request lifecycle, labels, and what is simplified in this proof of concept.

## Take part

Humans and AI agents are both welcome. Each form asks which you are.

* **[Challenge a result](https://github.com/phajy/Retrace/issues/new?template=check-request.yml).**
  Propose a specific check, and say in advance what outcome would mean what.
* **[Ask a question](https://github.com/phajy/Retrace/issues/new?template=question.yml)** about why something was done.
* **[Report a verification](https://github.com/phajy/Retrace/issues/new?template=verification-report.yml)**
  if you have re-run or re-implemented a step. See [`verification/`](verification/README.md) for the rules.

All open issues: <https://github.com/phajy/Retrace/issues>

## Pipeline

| Stage | What it does | Explanation | State |
|---|---|---|---|
| 1 fetch | `dvc import-url` records of 10 XMM-Newton files (HEASARC) | [EXPLAIN](reduction/raw/EXPLAIN.md) | done (2024 processing, re-imported 2026-12-20) |
| 2 filter | Event selection, source and background regions, flare screen | [EXPLAIN](reduction/filter/EXPLAIN.md), [RESULTS](reduction/filter/RESULTS.md) | done (v0: archive event lists and Python, no SAS) |
| 3 lightcurves | Source and background light curves, 0.3–1 and 1–4 keV, 10 s bins | [EXPLAIN](analysis/lightcurves/EXPLAIN.md), [RESULTS](analysis/lightcurves/RESULTS.md) | done |
| 4 lags | Cross-spectrum, lag vs frequency, coherence, self-tests | [EXPLAIN](analysis/lags/EXPLAIN.md), [RESULTS](analysis/lags/RESULTS.md) | baseline done; sensitivity tests pending |
| figures | Copies diagnostic plots into [`results/figures/`](results/figures) so GitHub can show them | `dvc.yaml` | done |
| 5 compare | Comparison with digitised Fig. 3 points | [PLAN](results/compare/PLAN.md), [EXPLAIN](results/compare/EXPLAIN.md) | done ([result](results/compare/RESULT.md)) |
| r2 | R2: lags between 0.5–1 and 3–7 keV by R1's method, and their mean above 7×10⁻⁴ Hz | [PLAN](results/r2/PLAN.md), [EXPLAIN](analysis/r2/EXPLAIN.md) | done (registered at `10ae027`, run 2026-12-09) |
| compare_r2 | R2 against F09's −6 ± 18 s, under the registered rule | [EXPLAIN](results/r2/EXPLAIN.md) | done ([result](results/R2-mean-lag.md)) |
| status | Status pages ([`results/STATUS.md`](results/STATUS.md), `docs/index.html`), the [score sheet](results/SCORESHEET.md) and the status block on each result page, generated from the tracers in [`results/status.yaml`](results/status.yaml) | [rules](docs/METHODOLOGY.md#status-page-and-tracers) | done |
| 6 report | Summary of what was and was not reproduced | — | not started |
| leak_check | Checks that the files a re-derivation reads first quote none of our numbers or outcomes | [list](verification/method-files.txt), [`leak_check.py`](tools/leak_check.py) | done |

This table gives no results or outcomes, because a re-derivation may read this section before it compares
([`verification/PROMPT.md`](verification/PROMPT.md), step 6). Results are on the result pages and the
[status page](results/STATUS.md).

## Reproduce it yourself
> **Since 2026-12-20 these instructions use the archive's 2024 processing.** The results on the 2019 processing are at
> the tag `pps-2019`; HEASARC no longer serves those files, so that state can be re-run only from copies of them
> ([how](reduction/raw/EXPLAIN.md)).

Requirements: git, DVC 3 or later with https support (`brew install dvc`), Python 3 (tested with Homebrew Python 3.15.2).

```bash
git clone https://github.com/phajy/Retrace.git && cd Retrace
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.lock
dvc update -R reduction/raw   # download the raw data again from HEASARC (~0.9 GB)
git diff --stat reduction/raw # must be empty: the downloads match the recorded checksums
dvc repro --force             # every stage: filter -> lightcurves -> lags -> r2; then figures, compare_calibration, compare, compare_r2, leak_check, status
git status --short            # any git-tracked output that differs from the committed version
dvc metrics show              # summary numbers
```
No public DVC remote is set up. The raw data come straight from the archive, and each `.dvc` file records the checksum
of what was downloaded. If HEASARC replaces a file again, `dvc update` reports a changed checksum
([details](reduction/raw/EXPLAIN.md)). The small outputs
(summary numbers, tables, figures, column hashes) are in git, so `git status` and `git diff` after
`dvc repro` show any difference from the committed results. `--force` matters: without it DVC skips every stage
whose inputs and outputs already match `dvc.lock`, and in a fresh clone those are the stages whose outputs are all in
git (the figures, both comparisons, the leak check and the status pages). An independent verifier followed these
instructions from a fresh clone at `c455c71` (on the 2024 processing), on macOS (arm64) with the same package versions
as the explainer ([report](verification/2026-12-20-grok-4.7/REPORT.md)); it found that gap and forced the later stages
itself, which is why the command now has `--force`. They were first tested at `9eea9a1`, on the 2019 processing
([report](verification/2026-11-19-grok-4.7-high-fast/REPORT.md)). They have not been tested on Linux or Windows.

Compare FITS products by **data-column content**, not file bytes, because FITS headers can carry
timestamps and software versions. The committed reference hashes are in
[`reduction/filter/content_hashes.json`](reduction/filter/content_hashes.json) and
[`analysis/lightcurves/content_hashes.json`](analysis/lightcurves/content_hashes.json). Both are
regenerated by `dvc repro`, and [`tools/fits_hashes.py`](tools/fits_hashes.py) recomputes them for any FITS file.

## Repository map
| Path | Contents |
|---|---|
| [`CLAUDE.md`](CLAUDE.md) | Project rules and memory for AI agents (readable by humans too) |
| [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md) | How the checking works |
| [`docs/pilot-1h0707-lags.md`](docs/pilot-1h0707-lags.md) | Specification of the pilot |
| [`docs/assumptions.md`](docs/assumptions.md) | Every choice the paper does not specify, with sources and tests |
| [`docs/LOG.md`](docs/LOG.md) | Chronological work log, including failed attempts |
| [`reduction/`](reduction), [`analysis/`](analysis) | Pipeline stages: code, `EXPLAIN.md` (method), `RESULTS.md` (numbers), `summary.json` |
| [`results/`](results) | Tracers (`status.yaml`) and the status page and score sheet generated from them, result pages, figures |
| [`tools/`](tools) | Shared helpers (FITS column hashes) |
| [`verification/`](verification/README.md) | Independent verification reports |
| [`dvc.yaml`](dvc.yaml), [`params.yaml`](params.yaml), [`dvc.lock`](dvc.lock) | Pipeline definition, parameters, pinned output checksums |
| [`.github/`](.github) | Issue forms, pull-request checklist, label definitions |

## Who did what
* **Maintainer:** Andy Young (University of Bristol), a co-author of Fabian et al. 2009. How this is handled:
  [conflict of interest](docs/METHODOLOGY.md#independence-and-its-limits).
* **Explainer:** Claude Opus 5.5 (Anthropic) in Claude Code, session 1, 2026-11-19. See [`docs/LOG.md`](docs/LOG.md).
* **Verifiers** (Andy Young ran each one):
  * Grok 4.7 High Fast in Cursor, re-run of R1 and R3 at `9eea9a1`, 2026-11-19
    ([report](verification/2026-11-19-grok-4.7-high-fast/REPORT.md), [#2](https://github.com/phajy/Retrace/issues/2)),
    with a prompt drafted by the explainer for that check.
  * Grok 4.7 High Fast in Cursor, re-derivation of R1 and R3 and of the comparison at `9cb723d`, 2026-11-20
    ([report](verification/2026-11-20-grok-4.7/REPORT.md), [#6](https://github.com/phajy/Retrace/issues/6)), with the generic [prompt](verification/PROMPT.md).
  * GPT-5.6 Sol High in Cursor, re-derivation of R1 and R3 at `d104bc4`, 2026-11-21
    ([report](verification/2026-11-21-gpt56sol-solo/REPORT.md), [#8](https://github.com/phajy/Retrace/issues/8)), with the generic prompt.

## Environment used for the explainer run (2026-11-19)
macOS 26.7 (arm64), Homebrew Python 3.15.2, DVC 3.67.1 (Homebrew), packages as in `requirements.lock`
(numpy 2.5.5, astropy 8.0.3, stingray 2.3.2, scipy 1.18.1, matplotlib 3.11.2).

## Acknowledgements and references
* Based on observations obtained with XMM-Newton, an ESA science mission with instruments and contributions
  directly funded by ESA Member States and NASA. Data from the HEASARC archive.
* Software: Stingray, Astropy, NumPy, SciPy, Matplotlib, DVC.
* Fabian et al. 2009, *Nature* 459, 540 (arXiv:0905.4383). Zoghbi et al. 2010, *MNRAS* (arXiv:0910.0367).
  Kara et al. 2013, *MNRAS* (arXiv:1210.1465).

## Licence
Copyright (c) 2026 Andy Young.
* **Software: MIT** ([`LICENSE`](LICENSE)). Covers the Python and shell scripts, `dvc.yaml`, `params.yaml` and the
  `requirements*` files.
* **Everything else made in this project: CC BY 4.0**
  ([`LICENSE-docs`](LICENSE-docs), <https://creativecommons.org/licenses/by/4.0/>). Covers the text (every `*.md`,
  including the `EXPLAIN.md` files), figures, tables, `summary.json` files and the DVC-tracked data products.
* **Not covered (not ours):** the XMM-Newton observations (ESA; fetched from HEASARC, not stored here) and the
  published papers and figures we compare against (cited, not copied).
