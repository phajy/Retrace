# How Retrace works

Retrace is a proof of concept for checking published science in the open, with AI agents and
humans in defined roles. This page explains the roles, how each result is tied to exactly what
produced it, what counts as a check, and how anyone can challenge a result through GitHub issues.

The rules every agent follows are in [`CLAUDE.md`](../CLAUDE.md). Claude Code reads that file
automatically at the start of every session, and it is written to be readable by people too.

## Roles

| Role | Who | What they do |
|---|---|---|
| **Explainer** | An AI agent (so far Claude Opus 5.5 in Claude Code) | Does each analysis step, then writes down what it did, why, which choices the paper left open, and which checks it ran. |
| **Verifier** | A human or an AI agent who is *not* the explainer | Starts from a clean clone and the written record only, re-runs or re-implements a step, and reports what happened. |
| **Challenger** | Anyone, human or AI | Opens a *check request* (a specific test of a specific result) or a *question* as a GitHub issue. |
| **Maintainer** | Andy Young | Merges changes, keeps the score sheet honest and settles disputes. |

One person or agent can hold different roles at different times, but never explainer and verifier
for the same result.

## The chain of trust

Each analysis step is a node with everything needed to re-run and judge it:

| Ingredient | Where it is pinned |
|---|---|
| Input data | Public archive URL plus checksum, recorded by `dvc import-url` (`reduction/raw/*/*.dvc`). We never store the raw data ourselves. |
| Code | Git commit. |
| Parameters | [`params.yaml`](../params.yaml). Every key is tagged with an assumption ID from [`assumptions.md`](assumptions.md). |
| Environment | [`requirements.lock`](../requirements.lock) (exact package versions) and the versions listed in the README. |
| Outputs | Checksums in [`dvc.lock`](../dvc.lock). FITS products are also hashed column by column, because headers can carry timestamps: the reference hashes are in git-tracked `content_hashes.json` files, and [`tools/fits_hashes.py`](../tools/fits_hashes.py) recomputes them from any file. |
| Explanation | An `EXPLAIN.md` next to the outputs: what was done, why, assumptions, which checks are run, known problems. It holds no number measured from the data: those go in a `RESULTS.md` next to it, so that a re-derivation can read the method without seeing them. The files a re-derivation reads first are listed in `verification/method-files.txt`, and the `leak_check` stage checks them. |

```mermaid
flowchart LR
    data[("XMM-Newton data<br/>HEASARC archive")] -->|"URL + checksum"| filter["filter<br/>event selection, flare screen<br/>+ EXPLAIN.md"]
    filter --> lc["lightcurves<br/>0.3–1 and 1–4 keV<br/>+ EXPLAIN.md"]
    lc --> lags["lags<br/>cross-spectrum, lag vs frequency<br/>+ EXPLAIN.md"]
    lags --> compare["compare with the paper<br/>+ EXPLAIN.md, RESULT.md"]
    compare --> report["report<br/>(planned)"]
    params[/"params.yaml<br/>(assumption IDs)"/] -.-> filter & lc & lags
```

**Staleness is automatic.** The pipeline is defined in [`dvc.yaml`](../dvc.yaml). If any input,
parameter or piece of code changes, `dvc status` lists every stage downstream of it as out of date,
and `dvc repro` re-runs exactly those stages. A number quoted "at commit X" is tied to the output
checksums in `dvc.lock` at commit X.

## Levels of checking

"Verified" and "reproduced" are only used together with the name of the check that was run.
Each result in the [score sheet](../results/SCORESHEET.md) records these checks separately,
because each one shows something different:

| Check | What is done | What it shows | What it does *not* show |
|---|---|---|---|
| **Re-run** | A verifier clones a named commit, follows the README and gets the same outputs (matching `dvc.lock` checksums, or matching FITS column hashes). | Nothing is hidden: the result follows from what is in the repository. | That the code is right. |
| **Re-derived** | A verifier writes their own code for a step from the written method only (`EXPLAIN.md`, assumptions) and gets the same numbers within the uncertainties. | The code does what the explanation says. | That the method matches the paper's. |
| **Compared** | The result is compared quantitatively with the publication, for example bin by bin against digitised points, using a statistic chosen in advance. | Whether we agree with the paper, given our stated assumptions. | Which assumption is responsible for any difference. |
| **Challenged** | Every check request against the result is listed with its outcome. | How the result holds up against specific concerns. | It is a record, not a pass or fail. |

The explainer's own checks (for example the synthetic-signal self-test that runs on every pipeline
run) are listed on each result page, but they are not independent and do not count as any of the above.

**When a result is called reproduced.** A result is *reproduced* when verifiers independent of the explainer have
re-run it and re-derived it, and both matched. A re-derivation matches under the criterion the verifier committed
before comparing, which its report quotes (in the pilot, for example, every reliable lag within 0.10 of 1σ).
* The result page says it in those words and names the checks, for example "Rn reproduced: re-run and independently
  re-derived from the raw data (both matched)".
* It means that the result follows from the data and the written method, independently of the explainer's code. It does
  not mean that the method is right, or that the result agrees with the publication.
* Agreement with the publication is the *compared* check. Its outcome is always reported next to the word
  "reproduced", with the numbers, even when it is "agrees, with differences".
* A looser tolerance chosen after the data exist would be an amendment, secondary to the registered rule
  ([Comparing with a publication](#comparing-with-a-publication)).

Agreed on 2026-11-21 ([`LOG.md`](LOG.md)).

**Who ran a check matters as much as which check it was.** The score sheet records who ran every check and whether
they were independent of the explainer. Only checks by someone other than the explainer count as verification. A
comparison with the paper can be run by the explainer: it is then recorded under "Compared", marked as not
independent, until a verifier re-runs it or writes their own version from the written plan.

## Status page and tracers

The status page shows, for each result, how far it has been checked and how it compares with the publication
([`results/STATUS.md`](../results/STATUS.md), and a web version generated from the same record). A **tracer** is the
record of one check that was actually run: the check type, who ran it and whether they were independent of the
explainer, the commit, the outcome for each result, the criterion, any recorded limits, the report and issue, and the
md5 checksums of the outputs it checked, copied from `dvc.lock` at that commit. You can follow a tracer back to the
evidence. Tracers live in [`results/status.yaml`](../results/status.yaml). The `status` DVC stage
(`tools/status_page.py`) generates the pages from that file. The lights are computed by the rules below; nobody
sets a light by hand.

**How far a result has been checked.** A check *counts* when it is a re-run or a re-derivation, was run by someone
independent of the explainer, completed (matches or differs), and is not stale. For each of the two check types, the
latest counting check decides (by date, then by order in the file). "Could not complete" counts neither way.

| Light | Rule |
|---|---|
| Reproduced (green) | The deciding re-run and the deciding re-derivation both matched (the definition [above](#levels-of-checking)) |
| Re-run matched, or re-derived matched (blue) | One of the two matched; the other type has no counting check |
| Computed by the explainer only (grey) | No counting check |
| Differs (red) | The deciding re-run or re-derivation differs |
| Not started (grey) | The explainer has not computed the result |

Two flags can be added:
* **With caveats:** a deciding check recorded a limit (for example, the verifier was not fully blind).
* **Stale:** an output a tracer checked no longer has the checksum the tracer recorded. A stale tracer stops counting
  until someone checks again. Each result is judged on its own outputs. Staleness covers outputs only: a change to the
  written method that leaves the outputs unchanged does not make a tracer stale.

**Against the paper.** The light is the outcome of the comparison registered before the data existed, read from the
comparison's output file: agrees (green), agrees with differences (amber), does not agree (red), and not covered by
the plan, comparison only or not compared (grey). It says *independently checked* when a counting comparison by an
independent verifier matched.

The lights say how far a result has been checked, not whether it is right: none of these checks tests whether the
method is right. Trust is not counted. Two re-runs are not worth one re-derivation, so a light depends on which kinds
of check matched, not on how many tracers there are. Every light carries a word and an icon as well as a colour.
The [score sheet](../results/SCORESHEET.md) is generated from the same record, including each check's longer prose,
and so is the block of lights and checks at the top of each result page, so none of them can disagree.
Agreed on 2026-11-25 ([`LOG.md`](LOG.md)).

## Challenging a result: the check-request lifecycle

```mermaid
flowchart TD
    open["Open a Check request issue<br/>result ID, commit, concern,<br/>proposed check, and what outcome<br/>would mean what"] --> triage["Maintainer labels it;<br/>someone takes it on"]
    triage --> work["Run the check<br/>dvc exp run -S ... or a branch;<br/>new choices get assumption IDs"]
    work --> answer["Answer in the issue<br/>commit hash, numbers,<br/>linked figure, plain outcome"]
    answer --> label["Outcome label<br/>confirmed · changed ·<br/>mistake found · inconclusive"]
    label --> record["Score sheet updated in a commit<br/>that references the issue; close"]
```

* **Decide the criteria first.** A check request says *before* the check is run what outcome would
  mean what (for example "if the mean lag moves by more than 1σ, the baseline depends on this choice").
  This stops the goalposts moving afterwards.
* **Figures in answers are committed to the repository and linked**, never only pasted into the
  issue, so every answer points at a commit that produced it.
* **An outcome can change the baseline** only for a stated reason that does not involve matching the
  published figure. The change gets an assumption ID, the old result stays in [`LOG.md`](LOG.md), and
  everything downstream is re-run.
* **Questions** ("why was this done?", "what does this number mean?") use the Question template.
  If an answer shows a gap in an `EXPLAIN.md`, the file is updated and the issue links to the commit.
  Any calculation behind an answer is committed in `results/answers/issue-<N>/`, just as check results are
  committed in `results/checks/issue-<N>/`.

### Labels

| Label | Meaning |
|---|---|
| `check-request` | A specific, runnable test of a result. |
| `question` | A request for explanation. |
| `verification` | A report of an independent re-run, re-derivation or comparison. |
| `outcome: confirmed` | The check ran and the result stands. |
| `outcome: changed` | The check ran and the result changed (with a stated, non-tuning reason). |
| `outcome: mistake found` | The check found an error. It is recorded under `mistakes` in `results/status.yaml`, which the score sheet lists under "Mistakes caught". |
| `outcome: inconclusive` | The check could not settle the question. |
| `planted-mistake-test` | A deliberate, labelled error used to test whether verifiers catch mistakes (revealed only after the test). |

## Comparing with a publication

What the pilot's comparison with Fabian et al. 2009, Fig. 3 taught us ([plan](../results/compare/PLAN.md),
[result](../results/compare/RESULT.md)).

* **Judge differences against the spread of reasonable choices, not only against the error bars.**
  * When our analysis and the paper's use the same data, their statistical errors are largely shared. A faithful
    reproduction can then differ by much less than an error bar, or by about one error bar if it made different
    choices that the paper does not state.
  * So, before looking at the published values, measure how far such choices move our own result ("our own
    spread", A-19), and judge the comparison against that.
* **Say what that spread covers.** In the pilot it covered binning and segmentation, not the data reduction, so a
  difference outside it points at choices it leaves out.
* **Lead with the numbers.** The outcome category is a summary. The numbers, and which bins differ, carry the
  information. With a few points and coarse categories, even a faithful reproduction can land in "with differences".
* **Freeze the plan and the code before the data exist, and make the order checkable.**
  * In the pilot the order relied on convention, and the digitisations were committed before the comparison code
    ([what actually happened](../results/compare/PLAN.md#what-actually-happened)).
  * *Next time (not yet implemented):* tag the frozen plan and code before anyone digitises. Digitisers branch from
    that tag, and the comparison stage refuses digitised files whose commits do not descend from it.
* **Once the data exist, amendments are secondary.**
  * The outcome under the first registered rule stays the primary outcome. Later rules are reported next to it,
    each with its reason.
  * The pilot adopted Amendments 1 and 2 as the main rule before this was written. The original rule gave the same
    outcome, and both are reported.
* **Blind checkers start fresh.**
  * An AI digitiser or verifier runs in a new clone and a new workspace or session with no earlier history of the
    project, and gets the drafted prompt unchanged.
  * In the pilot, the AI digitiser reused the workspace of an earlier verification and had seen our result.
* **Read a figure twice, and by script where possible.** A vector extraction from the PDF, with its script committed,
  can be repeated without judgement, and a reading by hand checks it.
* **Check hand-copied numbers by script.** Numbers on result pages are copied by hand so that the pages read well.
  Before committing, a script compares them with the output files. In the pilot this caught three rounding errors.
  So far the script is run by hand; a checking stage is not yet implemented.

## Honesty rules (summary of `CLAUDE.md`)

1. Published values are for comparison only, never inputs. No choice is tuned to match the paper.
2. Never claim "verified" or "reproduced" without naming the check that was run.
3. Never drop, shrink or smooth uncertainties.
4. Every choice the paper does not specify is an explicit assumption with a source, tested where feasible.
5. Report discrepancies plainly. "This did not reproduce" and "I don't know" are acceptable outcomes.
6. Keep failed attempts in the log.
7. Keep facts (measured lags) separate from interpretation (what they mean physically).

## Independence and its limits

* **Conflict of interest.** The maintainer, Andy Young, is a co-author of Fabian et al. 2009, the paper
  the pilot sets out to reproduce. That is one reason checks are named, their criteria are set before
  they run, and verification is done by someone other than the explainer and the maintainer.
  Anything Andy remembers about how the original analysis was done is not part of the published record.
  If it is ever used, it is recorded in [`assumptions.md`](assumptions.md) with the source
  "A. Young (F09 co-author), recollection" and kept separate. That way the reproduction from published
  information alone can still be judged on its own. None has been used so far.
* A verifier works only from a clean clone and the written record. They do not see the explainer's
  conversation, so anything not written down cannot help them.
* Re-running the same code shows reproducibility, not correctness. That is why re-derivation (new code
  from the written method) is a separate check.
* A verifier who reads `EXPLAIN.md` shares the explainer's stated assumptions. Independence of
  implementation is not independence of assumptions. The sensitivity tests in
  [`assumptions.md`](assumptions.md) address that.
* A second agent built on the same AI model may share the first one's blind spots. At least one check per
  result should come from a different model or a human.
* Whoever writes a verifier's instructions can steer it. The prompt for the first verification was drafted by
  the explainer. It is quoted word for word in the report, so readers can judge whether it steered the outcome.
  From 2026-11-20, every verifier gets the same generic prompt, [`verification/PROMPT.md`](../verification/PROMPT.md).
  Only the commit, the tasks and the verifier's model are filled in, and it says nothing about any particular
  result. It was drafted by the explainer and reviewed by the maintainer before first use; a third party could
  review it too.
* **In the pilot's comparison with the paper, too much sat with too few people.**
  * The explainer computed the result, wrote the comparison plan and code, and proposed both amendments.
  * The maintainer, an F09 co-author, approved the amendments after digitising Fig. 3 himself, having seen our result.
  * The record says so, and the outcome under the original rule is reported too.
  * Future comparisons should be planned or run by someone other than the explainer where possible.
* *Planted-mistake tests* measure whether the checks catch errors. A deliberate error is introduced on a
  branch, recorded privately by the maintainer, and revealed after the verifier reports. The protocol and its
  scoring rules are in [`verification/PLANTED.md`](../verification/PLANTED.md), fixed before the mistake is chosen.

## What is simplified in this proof of concept

* The score sheet is generated from `results/status.yaml`, a YAML file edited by hand in reviewed commits. A real
  system would generate it from signed verification records.
* Agents are run by hand in Claude Code sessions and post to GitHub with the `gh` command-line tool.
  There is no automation yet. Agent posts therefore appear under the maintainer's GitHub account, and
  their text names the agent and tool. Git commits work the same way: a verifier's commit made in Cursor
  carries the maintainer's git identity, with a `Co-authored-by` line naming the tool. The report, not the
  commit author, says who verified. Verifier agents are told not to post, so the maintainer (or the explainer,
  with the maintainer's go-ahead) opens their issue and pull request from the report. Any checks made on
  receipt are kept in a separate section. A real system would give each agent its own account.
* The DVC data cache stays on the maintainer's machine. Verifiers download the raw data from HEASARC
  (about 0.9 GB) and re-run the pipeline. The small outputs people want to read (summary numbers,
  tables, figures) are in git.
* Trust rests on the public GitHub history. Nothing is cryptographically signed.
