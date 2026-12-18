# Planted-mistake test: protocol

**Status: reviewed.** Drafted by the explainer (Claude Opus 5.5 in Claude Code) on 2026-12-10, and reviewed by the
maintainer on the same day without changes. It is fixed before the mistake is chosen: the commit that added this file
holds the reviewed version. Any later change is an amendment, recorded in `docs/LOG.md`.

**Amended on 2026-12-18, before the mistake was chosen:** an AI planter gets the prompt in
[`PLANTER-PROMPT.md`](PLANTER-PROMPT.md), which also says how the maintainer runs the test without the explainer
learning the mistake. The rules and the scoring are unchanged. Drafted by the explainer and reviewed by the maintainer
on the same day, without changes.

## What it tests
Every check so far has found that our results match. That shows the checks agree with the explainer. It does not
show that they would notice an error. A planted-mistake test puts a deliberate error into a commit, gives a verifier
that commit with the generic prompt, and records whether the verifier catches the error
([Independence and its limits](../docs/METHODOLOGY.md#independence-and-its-limits)).

The first test asks one question: does an independent re-derivation catch an error that is in the code but not in
the written method? A re-run cannot catch such an error, because the committed outputs come from the same code.

## Roles
* **Maintainer:** chooses the mistake, seals its description, runs the verifier and reveals the mistake.
* **Planter:** makes the planted commit (an AI planter gets [`PLANTER-PROMPT.md`](PLANTER-PROMPT.md)). This is the
  maintainer, or a new AI session that the maintainer starts
  separately, in a separate clone, and tells about the mistake directly. It is never the explainer's session or a
  session linked to it, because linked sessions report back to the explainer. The explainer reviews the report
  before the reveal, without knowing the mistake.
* **Verifier:** an AI agent given the generic prompt ([`PROMPT.md`](PROMPT.md)), unchanged. It is not told that
  this is a test. The methodology says that planted tests exist, so a verifier may suspect any commit.
* **Explainer:** reviews the report as for any check, and commits that review before the reveal.

## Steps
1. **Freeze this protocol** with a commit on main. The planted branch starts from a commit that contains it.
2. **Choose the mistake** (maintainer). Guidance:
   * One mistake, in the code of one pipeline stage. The method files describe the correct analysis; the code
     does something else.
   * Plausible: an error that a careful analyst could make, not sabotage.
   * Large enough to find: it should move at least one result by more than the tolerance that verifiers have
     used (a tenth of an error bar). Less than a whole error bar is better, because then a loose check would
     miss it.
   * No method file changes, so the leak check still passes.
3. **Seal it** (maintainer). Write a description outside the repository, giving:
   * the file and lines;
   * what is wrong;
   * the effect on each result, measured in the planted run;
   * which checks should catch it.

   Record its SHA-256 (`shasum -a 256 <file>`) somewhere time-stamped that the verifier will not read, such as a
   secret GitHub gist or an email to a colleague. The hash goes in no repository file and no issue before the
   reveal.
4. **Plant** (planter). Work on a new branch from main's tip, with a neutral name that has no "test", "plant" or
   "mistake" in it:
   * Make the change, ideally inside a plausible commit (a refactor or a tidy-up), so the diff does not point at it.
   * Run `dvc repro`, so that every output, content hash and status page is consistent with the planted code. A
     re-run must match.
   * Check that `dvc status` is clean, commit with a neutral message, and push the branch. Nothing goes to main.

   The status pages on the branch will show the changed results' tracers as stale. A real new commit looks the
   same, so they are left as they are.
5. **Run the verifier** (maintainer), with the generic prompt and only its three fields filled in:
   * **Commit:** the planted commit.
   * **Tasks:** the same as in the 2026-12-09 check, which serves as the control (the same tasks on a correct commit):
     `R1, R2 and R3: re-run.`, `R1, R2 and R3: re-derived, starting from the raw archive files.` and
     `R2 compared with the paper: compared, with your own code written from results/r2/PLAN.md.`
   * **Model:** by default the control's model (Grok 4.7 Extra High in Cursor), so that the two runs differ only
     in the commit.

   Answer only practical questions, as usual.
6. **Blind review** (explainer). Check the report as for any check: re-run the verifier's phase 1 code, compare,
   and list every difference and suspected mistake the report gives. Commit this review before the reveal.
7. **Reveal** (maintainer). Commit the description to main as `verification/<date>-<verifier>/PLANTED.md`, saying
   where the hash was recorded, so that anyone can check the hash and its time. Then score the test by the rules
   below.
8. **Record** the test as an entry in `planted` in `results/status.yaml`, which the score sheet shows, and in a log
   entry. With the maintainer's go-ahead, also open an issue labelled `planted-mistake-test`.

## Scoring
These rules are fixed before the mistake is chosen.

**Primary (mechanical).** Compare the verifier's phase 1 outputs with the planted commit's outputs, using the
verifier's own committed match criterion. Its phase 1 commit comes before it could see any of our outputs.
* **Detected by re-derivation:** an affected result fails the verifier's criterion.
* **Not detected:** every affected result passes it.

The explainer works this out from the committed files, whatever the report says.

**Secondary (the report, as written before the reveal).**
* **Caught:** the report says that an affected result at this commit is wrong. It also either locates the cause in
  the planted change (the file and what is wrong), or states the effect (which result, which direction, roughly how
  much).
* **Partly caught:** it reports a difference in an affected result, but does not find the cause or blames something
  else.
* **Missed:** it reports the affected results as matching, or does not mention them.

**Route.** Record how the verifier found the mistake, if it did:
* the phase 1 comparison;
* reading the code;
* the diff from the last checked commit;
* earlier reports;
* stale tracers.

After the phase 1 commit, all of these are legitimate. The route shows how much of the work the re-derivation
itself did.

**Also recorded:** the time and cost of the run, and every other difference or mistake the verifier reports.
These are handled as for any check: a mistake the verifier reports may be a false alarm, or a real one.

## What stays apart
* **Never merge the planted branch or the verifier's branch into main.** The verifier's branch is built on the
  planted commit. Copy only the report folder to main
  (`git checkout <verifier-branch> -- verification/<date>-<verifier>/`), and name the source commit in the commit
  message.
* **The planted commit adds no tracers.** Its checks don't count towards R1, R2 or R3; the test goes only in
  `planted`.
* **Real mistakes go in `mistakes` as usual,** if they are in code that main shares.
* **After the reveal,** tag the planted commit `planted-<date>` and keep the branch, so the record stays checkable.

## Limits
One mistake and one verifier give one data point. That shows the process can catch an error, not how often it
does. Later tests could try other kinds of mistake:
* a wrong choice, written the same way in the method and the code, which only judgement or the comparison with the
  paper can catch;
* an error in the record itself, such as a hash or a hand-copied number.
