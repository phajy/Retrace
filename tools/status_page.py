#!/usr/bin/env python3
"""Generate the Retrace status pages and the score sheet from results/status.yaml.

Writes results/STATUS.md (rendered by GitHub inside the repository), docs/index.html (a self-contained page for
GitHub Pages) and results/SCORESHEET.md (every check and every mistake caught, in full). The lights are computed from
the tracers by the rules in docs/METHODOLOGY.md ("Status page and tracers"); this script is the only place they are
set.

    python tools/status_page.py                    # write the three pages (the `status` DVC stage runs this)
    python tools/status_page.py --verify-history   # also check every tracer's checksums against git history

A tracer is stale when an output it checked no longer has the md5 it recorded. Stale tracers stop counting.
"""
import argparse
import datetime as dt
import hashlib
import html
import json
import os
import re
import string
import subprocess
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATUS_YAML = "results/status.yaml"
OUT_MD = "results/STATUS.md"
OUT_HTML = "docs/index.html"
OUT_SHEET = "results/SCORESHEET.md"
RULES_ANCHOR = "docs/METHODOLOGY.md#status-page-and-tracers"

CHECKS = ("re-run", "re-derived", "compared", "challenge")
CHECK_OUTCOMES = ("matches", "differs", "could not complete")
CHALLENGE_OUTCOMES = ("confirmed", "changed", "mistake found", "inconclusive")
COMPARISON_OUTCOMES = ("agrees", "agrees, with differences", "does not agree", "not covered by the plan")

# Light keys -> (word, tone). Tones: ok (green), part (blue), warn (amber), bad (red), none (grey).
LEVELS = {
    "not started": ("Not started", "none"),
    "computed": ("Computed by the explainer only", "none"),
    "re-run": ("Re-run matched", "part"),
    "re-derived": ("Re-derived matched", "part"),
    "reproduced": ("Reproduced", "ok"),
    "differs": ("Differs", "bad"),
}
PAPER = {
    "agrees": ("Agrees with the paper", "ok"),
    "agrees, with differences": ("Agrees with the paper, with differences", "warn"),
    "does not agree": ("Does not agree with the paper", "bad"),
    "not covered by the plan": ("Not covered by the comparison plan", "none"),
    "comparison only": ("Comparison only", "none"),
    "not compared": ("Not compared", "none"),
}
OUTCOME_TONE = {
    "matches": "ok", "confirmed": "ok", "agrees": "ok",
    "differs": "bad", "changed": "bad", "mistake found": "bad", "does not agree": "bad",
    "agrees, with differences": "warn",
    "could not complete": "none", "inconclusive": "none", "not covered by the plan": "none",
}
EMOJI = {"ok": "🟢", "part": "🔵", "warn": "🟡", "bad": "🔴", "none": "⚪"}
OUTCOME_EMOJI = {"ok": "✅", "bad": "❌", "warn": "🟡", "none": "➖"}


class Problem(Exception):
    pass


# ---------------------------------------------------------------- reading and checking the record

def path(p):
    return os.path.join(ROOT, p)


def md5(p):
    h = hashlib.md5()
    with open(path(p), "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def lookup(ref):
    """'file.json:a/b/0' -> value in that JSON file."""
    fname, _, keys = ref.partition(":")
    with open(path(fname)) as f:
        value = json.load(f)
    for key in keys.split("/") if keys else []:
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def files_read(record):
    """Every file whose content this script reads, so the DVC stage can list them all as dependencies."""
    files = set()
    for r in record["results"]:
        files.update(r.get("outputs", []))
        for ref in (r.get("ours") or {}).get("values", {}).values():
            files.add(ref.split(":")[0])
        if (r.get("comparison") or {}).get("outcome_from"):
            files.add(r["comparison"]["outcome_from"].split(":")[0])
    for t in record["tracers"]:
        files.update(t["outputs"])
    return files


def validate(record):
    ids = [r["id"] for r in record["results"]]
    by_id = {r["id"]: r for r in record["results"]}
    seen = set()
    for t in record["tracers"]:
        where = f"tracer {t.get('id')}"
        for key in ("id", "check", "date", "by", "short", "independent", "commit", "results", "outputs",
                    "independence", "outcome_detail"):
            if key not in t:
                raise Problem(f"{where}: missing '{key}'")
        if t["id"] in seen:
            raise Problem(f"{where}: duplicate id")
        seen.add(t["id"])
        if t["check"] not in CHECKS:
            raise Problem(f"{where}: unknown check '{t['check']}'")
        if not isinstance(t["date"], dt.date):
            raise Problem(f"{where}: date must be YYYY-MM-DD")
        if not re.fullmatch(r"[0-9a-f]{7,40}", str(t["commit"])):
            raise Problem(f"{where}: commit must be a hash")
        for rid, res in t["results"].items():
            if rid not in by_id:
                raise Problem(f"{where}: unknown result {rid}")
            out = res.get("outcome")
            if t["check"] == "challenge":
                allowed = CHALLENGE_OUTCOMES
            elif t["check"] == "compared" and not t["independent"]:
                allowed = COMPARISON_OUTCOMES
            else:
                allowed = CHECK_OUTCOMES
            if out not in allowed:
                raise Problem(f"{where}: outcome '{out}' for {rid} is not one of {allowed}")
            if out.lower() not in t["outcome_detail"].lower():
                raise Problem(f"{where}: outcome_detail does not name the outcome '{out}' for {rid}")
            missing = [p for p in by_id[rid].get("outputs", []) if p not in t["outputs"]]
            if missing:
                raise Problem(f"{where}: covers {rid} but records no checksum for {missing}")
        for p, h in t["outputs"].items():
            if not re.fullmatch(r"[0-9a-f]{32}", str(h)):
                raise Problem(f"{where}: '{p}' needs a full md5")
    if len(set(ids)) != len(ids):
        raise Problem("duplicate result id")
    for name, keys in (("mistakes", ("date", "what", "caught_by", "how", "fixed_in")),
                       ("planted", ("date", "error", "verifier", "caught", "notes"))):
        if not isinstance(record.get(name), list):
            raise Problem(f"'{name}' must be a list (it may be empty)")
        for i, item in enumerate(record[name]):
            missing = [k for k in keys if k not in item]
            if missing:
                raise Problem(f"{name} entry {i + 1}: missing {missing}")
            if not isinstance(item["date"], dt.date):
                raise Problem(f"{name} entry {i + 1}: date must be YYYY-MM-DD")

    with open(path("dvc.yaml")) as f:
        stage = yaml.safe_load(f)["stages"].get("status")
    if stage is None:
        raise Problem("dvc.yaml has no 'status' stage")
    deps = set(stage.get("deps", []))
    undeclared = sorted(files_read(record) - deps)
    if undeclared:
        raise Problem(f"dvc.yaml 'status' stage must list these as deps: {undeclared}")


# ---------------------------------------------------------------- the rules (docs/METHODOLOGY.md)

def evaluate(record):
    current = {p: (md5(p) if os.path.exists(path(p)) else None) for p in files_read(record)}
    tracers = record["tracers"]
    order = {t["id"]: i for i, t in enumerate(tracers)}
    by_id = {r["id"]: r for r in record["results"]}
    for t in tracers:
        # Stale for a result when one of that result's outputs (or, for a comparison, the comparison's output)
        # no longer has the checksum the tracer recorded. Each result is judged on its own outputs only.
        t["_stale"] = {}
        for rid in t["results"]:
            relevant = set(by_id[rid].get("outputs", []))
            source = (by_id[rid].get("comparison") or {}).get("outcome_from")
            if t["check"] == "compared" and source:
                relevant.add(source.split(":")[0])
            t["_stale"][rid] = sorted(p for p in relevant if current.get(p) != t["outputs"].get(p))

    def latest(cands):
        return max(cands, key=lambda t: (t["date"], order[t["id"]])) if cands else None

    status = {}
    for r in record["results"]:
        rid = r["id"]
        mine = [t for t in tracers if rid in t["results"]]
        counting = [t for t in mine if t["independent"] and t["check"] in ("re-run", "re-derived")
                    and t["results"][rid]["outcome"] in ("matches", "differs") and not t["_stale"][rid]]
        deciding = {c: latest([t for t in counting if t["check"] == c]) for c in ("re-run", "re-derived")}
        got = {c: (t["results"][rid]["outcome"] if t else None) for c, t in deciding.items()}

        if not r.get("computed"):
            level = "not started"
        elif "differs" in got.values():
            level = "differs"
        elif got["re-run"] == "matches" and got["re-derived"] == "matches":
            level = "reproduced"
        elif got["re-run"] == "matches":
            level = "re-run"
        elif got["re-derived"] == "matches":
            level = "re-derived"
        else:
            level = "computed"

        caveats = []
        for t in deciding.values():
            if t:
                caveats += [(t, c) for c in t.get("caveats", []) + t["results"][rid].get("caveats", [])]

        comp = r.get("comparison") or {}
        paper_note, paper_checked, paper_stale = comp.get("note") or comp.get("only"), False, False
        if comp.get("outcome_from"):
            paper = lookup(comp["outcome_from"])
            if paper not in COMPARISON_OUTCOMES:
                raise Problem(f"{rid}: comparison outcome '{paper}' is not one of {COMPARISON_OUTCOMES}")
            compared = [t for t in mine if t["check"] == "compared"]
            paper_checked = any(t["independent"] and t["results"][rid]["outcome"] == "matches"
                                and not t["_stale"][rid] for t in compared)
            paper_stale = bool(compared) and all(t["_stale"][rid] for t in compared)
        elif comp.get("only"):
            paper = "comparison only"
        else:
            paper = "not compared"

        status[rid] = {
            "level": level, "caveats": caveats, "stale": [t for t in mine if t["_stale"][rid]], "deciding": deciding,
            "paper": paper, "paper_note": paper_note, "paper_checked": paper_checked, "paper_stale": paper_stale,
            "tracers": sorted(mine, key=lambda t: (t["date"], order[t["id"]]), reverse=True),
            "ours": render_ours(r.get("ours")),
        }
    return status, current


class _Fmt(string.Formatter):
    def format_field(self, value, spec):
        if spec == "minus1":
            s = f"{value:.1f}"
        elif spec == "sci1":
            mant, exp = f"{value:.1e}".split("e")
            sup = str(int(exp)).translate(str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"))
            s = f"{mant}×10{sup}"
        else:
            s = format(value, spec)
        return s.replace("-", "−")


def render_ours(ours):
    if not ours:
        return None
    values = {k: lookup(ref) for k, ref in ours.get("values", {}).items()}
    return _Fmt().format(ours["text"], **values)


# ---------------------------------------------------------------- Markdown (results/STATUS.md)

def md_link(repo_path, base="results"):
    return os.path.relpath(repo_path.split("#")[0], base) + ("#" + repo_path.split("#")[1] if "#" in repo_path else "")


def write_md(record, status, current):
    repo, paper = record["repository"], record["paper"]
    L = [
        "<!-- Generated by tools/status_page.py from results/status.yaml. Do not edit; run `dvc repro status`. -->",
        f"# Retrace status: {paper['authors']}",
        "",
        f"*{paper['title']}*, {paper['journal']} ([arXiv:{paper['arxiv']}](https://arxiv.org/abs/{paper['arxiv']})). "
        f"{paper['subject']}.",
        "",
        "Each light is computed from *tracers*, the records of individual checks, by fixed "
        f"[rules]({md_link(RULES_ANCHOR)}). The lights say how far a result has been checked, not whether it is right. "
        f"Last check recorded: {max(t['date'] for t in record['tracers']).isoformat()}. "
        "A [web version](https://phajy.github.io/Retrace/) and the [score sheet](SCORESHEET.md), which lists every "
        "check and every mistake caught in full, are generated from the same record.",
        "",
        "| Result | How far it has been checked | Against the paper |",
        "|---|---|---|",
    ]
    for r in record["results"]:
        s = status[r["id"]]
        rid = f"[{r['id']}](#{r['id'].lower()})"
        L.append(f"| {rid} {r['title']} | {md_level(s)} | {md_paper(s)} |")
    for r in record["results"]:
        s = status[r["id"]]
        L += ["", f"## {r['id']}", "", f"**{r['title']}**", ""]
        L.append(f"* **How far it has been checked:** {md_level(s)}")
        L.append(f"* **Against the paper:** {md_paper(s)}" + (f". {s['paper_note']}" if s["paper_note"] else ""))
        L.append(f"* **{paper['short']}:** {r['published']}")
        if s["ours"]:
            L.append(f"* **Ours:** {s['ours']}")
        if r.get("page"):
            L.append(f"* **Result page:** [{r['page']}]({md_link(r['page'])})")
        if s["caveats"]:
            L += ["", "Caveats on the checks that set the light:", ""]
            L += [f"* **{t['check']}, {t['short']}:** {c} ([tracer](#{t['id']}))" for t, c in s["caveats"]]
        if s["tracers"]:
            L += ["", "Tracers, newest first:", ""]
            for t in s["tracers"]:
                L += md_tracer(t, r["id"], repo)
    L += ["", "## Output checksums now", "", "| Output | md5 |", "|---|---|"]
    L += [f"| `{p}` | `{h}` |" for p, h in sorted(current.items())]
    L += ["", "Source: [`results/status.yaml`](status.yaml). Generator: [`tools/status_page.py`](../tools/status_page.py).",
          "Text and data: CC BY 4.0.", ""]
    with open(path(OUT_MD), "w") as f:
        f.write("\n".join(L))


def md_level(s):
    word, tone = LEVELS[s["level"]]
    out = f"{EMOJI[tone]} **{word}**"
    if s["caveats"]:
        out += " · ⚠️ with caveats"
    if s["stale"]:
        out += " · ⏳ some tracers stale"
    return out


def md_paper(s):
    word, tone = PAPER[s["paper"]]
    out = f"{EMOJI[tone]} **{word}**"
    if s["paper_checked"]:
        out += " · independently checked"
    if s["paper_stale"]:
        out += " · ⏳ stale"
    return out


def md_tracer(t, rid, repo):
    res = t["results"][rid]
    tone = OUTCOME_TONE[res["outcome"]]
    head = (f"* <a id=\"{t['id']}\"></a>{OUTCOME_EMOJI[tone]} **{t.get('title') or t['check']}** · "
            f"{t['short']} · {t['date'].isoformat()} · [`{t['commit']}`]({repo}/commit/{t['commit']}) · "
            f"**{res['outcome']}**")
    head += " · independent" if t["independent"] else " · not independent"
    stale = t["_stale"][rid]
    if stale:
        head += " · ⏳ stale"
    links = []
    if t.get("report"):
        links.append(f"[report]({md_link(t['report'])})")
    if t.get("issue"):
        links.append(f"[#{t['issue']}]({repo}/issues/{t['issue']})")
    lines = [head + (" · " + " · ".join(links) if links else "")]
    sub = [f"Run by {t['by']}."]
    if res.get("criterion"):
        sub.append(f"Criterion: {res['criterion']}.")
    if res.get("note"):
        sub.append(res["note"])
    if t.get("summary"):
        sub.append(t["summary"])
    lines.append("  " + " ".join(sub))
    for c in t.get("caveats", []) + res.get("caveats", []):
        lines.append(f"  * ⚠️ {c}")
    if stale:
        lines.append(f"  * ⏳ Stale: {', '.join(stale)} changed since this check.")
    return lines


# ---------------------------------------------------------------- Markdown (results/SCORESHEET.md)

def cell(text):
    """Table-cell safe: one line, no bare pipes."""
    return " ".join(str(text).split()).replace("|", "\\|")


def sheet_links(t, repo):
    links = []
    if t.get("report"):
        label = "result" if os.path.basename(t["report"]) == "RESULT.md" else "report"
        links.append(f"[{label}]({md_link(t['report'])})")
    if t.get("issue"):
        links.append(f"[#{t['issue']}]({repo}/issues/{t['issue']})")
    return links


def sheet_entry(t, rid, repo):
    """One check of one result, for a cell of the Results table."""
    res = t["results"][rid]
    who = f"{t['date'].isoformat()}, {t['short']}, {'independent' if t['independent'] else 'not independent'}"
    links = sheet_links(t, repo)
    out = [f"**{res['outcome']}** at `{t['commit']}` ({who}" + (f"; {', '.join(links)}" if links else "") + ")."]
    if res.get("criterion"):
        out.append(f"Criterion: {res['criterion']}.")
    if res.get("note"):
        out.append(res["note"])
    cav = t.get("caveats", []) + res.get("caveats", [])
    if cav:
        out.append("Limits: " + " ".join(cav))
    if t["_stale"][rid]:
        out.append(f"⏳ Stale: {', '.join(t['_stale'][rid])} changed since this check.")
    return " ".join(out)


def sheet_column(r, check, s, order, repo):
    """The Results-table cell for one kind of check: the check that sets the light first (if any), then the rest."""
    rid = r["id"]
    mine = [t for t in s["tracers"] if t["check"] == check]
    if not mine:
        if check == "compared" and (r.get("comparison") or {}).get("only"):
            return "comparison only: " + r["comparison"]["only"]
        return "—"
    key = lambda t: (t["date"], order[t["id"]])
    first = s["deciding"].get(check) or (min(mine, key=key) if check == "compared" else max(mine, key=key))
    parts = [sheet_entry(first, rid, repo)]
    for t in sorted((t for t in mine if t is not first), key=key):
        label = "Earlier" if t["date"] < first["date"] else "Later" if t["date"] > first["date"] else "Also"
        parts.append(f"{label}: {sheet_entry(t, rid, repo)}")
    return "<br>".join(parts)


def sheet_challenges(r, s, repo):
    out = []
    for t in sorted((t for t in s["tracers"] if t["check"] == "challenge"), key=lambda t: t["date"]):
        res = t["results"][r["id"]]
        title = t.get("title") or "challenge"
        if t.get("issue"):
            title = re.sub(rf"^#{t['issue']}\b", f"[#{t['issue']}]({repo}/issues/{t['issue']})", title)
        links = [l for l in sheet_links(t, repo) if not l.startswith("[#")]
        out.append(f"{title}: **{res['outcome']}** ({t['date'].isoformat()}, {t['short']}, "
                   f"{'independent' if t['independent'] else 'not independent'}"
                   + (f"; {', '.join(links)}" if links else "") + ")")
    return "<br>".join(out) if out else "—"


def write_sheet(record, status):
    repo, paper = record["repository"], record["paper"]
    order = {t["id"]: i for i, t in enumerate(record["tracers"])}
    L = [
        "<!-- Generated by tools/status_page.py from results/status.yaml. Do not edit; run `dvc repro status`. -->",
        "# Score sheet",
        "",
        "Which results have been checked, by which check, by whom, and which mistakes were caught.",
        f"The checks are defined in [How Retrace works]({md_link('docs/METHODOLOGY.md#levels-of-checking')}).",
        "An entry changes only when a named check has actually been run, and the commit that changes it says which.",
        "Every check records who ran it and whether they were independent of the explainer. Only checks by someone "
        "other than the explainer count as verification. A result whose re-run and re-derivation have both matched is "
        f"called *reproduced* ([what it means]({md_link('docs/METHODOLOGY.md#levels-of-checking')})); its comparison "
        "with the publication is reported next to it.",
        "",
        "This page is generated from [`status.yaml`](status.yaml), where each check is recorded as a *tracer*, by the "
        "same script as the [status page](STATUS.md), so the two cannot disagree. To record a check, add its tracer "
        "there; never edit this page.",
        "",
        "## Results",
        "In each column, the check that sets the result's light comes first "
        f"([rules]({md_link(RULES_ANCHOR)})). *Earlier*, *Later* and *Also* (same day) mark the other checks of "
        "that kind. Limits are the caveats recorded for a check.",
        "",
        "| ID | Result (published value) | Explainer | Re-run | Re-derived | Compared | Challenges |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in record["results"]:
        s = status[r["id"]]
        rid = f"[{r['id']}]({md_link(r['page'])})" if r.get("page") else r["id"]
        if r.get("computed"):
            c = r["computed"]
            explainer = f"computed {c['date'].isoformat()}, at `{c['commit']}`" + (f": {s['ours']}" if s["ours"] else "")
        else:
            explainer = "not started"
        row = [rid, f"{r['title']} ({paper['short']}: {r['published']})", explainer]
        row += [sheet_column(r, c, s, order, repo) for c in ("re-run", "re-derived", "compared")]
        row.append(sheet_challenges(r, s, repo))
        L.append("| " + " | ".join(cell(x) for x in row) + " |")
    L += ["", f"{paper['short']} = {paper['authors']}, {paper['journal']} (arXiv:{paper['arxiv']}).", ""]

    L += ["## Checks run",
          "One row per tracer, in the order recorded.",
          "",
          "| Date | Result | Check | Run by (human, or model and tool) | Independent of the explainer? | Commit | Outcome "
          "| Report |",
          "|---|---|---|---|---|---|---|---|"]
    for t in record["tracers"]:
        check = t["check"] + (f", {t['check_detail']}" if t.get("check_detail") else "")
        indep = f"**{'yes' if t['independent'] else 'no'}**: {t['independence']}"
        commit = f"`{t['commit']}`" + (f" ({t['commit_note']})" if t.get("commit_note") else "")
        outcome = t["outcome_detail"]
        stale = [rid for rid, files in t["_stale"].items() if files]
        if stale:
            outcome += f". ⏳ Stale for {', '.join(stale)}: an output it checked has changed since"
        row = [t["date"].isoformat(), ", ".join(t["results"]), check, t["by"], indep, commit, outcome,
               ", ".join(sheet_links(t, repo)) or "—"]
        L.append("| " + " | ".join(cell(x) for x in row) + " |")

    L += ["", "## Mistakes caught", "In the order they were recorded.", "",
          "| Date | What | Caught by | How | Fixed in |", "|---|---|---|---|---|"]
    for m in record["mistakes"]:
        row = [m["date"].isoformat(), m["what"], m["caught_by"], m["how"], m["fixed_in"]]
        L.append("| " + " | ".join(cell(x) for x in row) + " |")

    L += ["", "## Planted-mistake tests",
          "Deliberate errors introduced to test whether verifiers catch them (see",
          f"[Independence and its limits]({md_link('docs/METHODOLOGY.md#independence-and-its-limits')})). "
          "Recorded here only after the verifier has reported.",
          "", "| Date | Planted error | Verifier | Caught? | Notes |", "|---|---|---|---|---|"]
    for m in record["planted"]:
        row = [m["date"].isoformat(), m["error"], m["verifier"], m["caught"], m["notes"]]
        L.append("| " + " | ".join(cell(x) for x in row) + " |")
    if not record["planted"]:
        L.append("| — | — | — | — | — |")
    L += ["", "Source: [`results/status.yaml`](status.yaml). Generator: "
              "[`tools/status_page.py`](../tools/status_page.py). Text and data: CC BY 4.0.", ""]
    with open(path(OUT_SHEET), "w") as f:
        f.write("\n".join(L))


# ---------------------------------------------------------------- HTML (docs/index.html)

ICONS = {
    "ok": '<circle cx="8" cy="8" r="6.25"/><path d="M5.2 8.2l1.9 1.9 3.7-3.9"/>',
    "part": '<circle cx="8" cy="8" r="6.25"/><path d="M8 1.75a6.25 6.25 0 0 1 0 12.5z" fill="currentColor"/>',
    "warn": '<circle cx="8" cy="8" r="6.25"/><path d="M8 4.6v4.2M8 11.1v.3"/>',
    "bad": '<circle cx="8" cy="8" r="6.25"/><path d="M5.6 5.6l4.8 4.8M10.4 5.6l-4.8 4.8"/>',
    "none": '<circle cx="8" cy="8" r="6.25" stroke-dasharray="2.4 2.2"/>',
    "caveat": '<path d="M8 2.2l6.2 11H1.8z"/><path d="M8 6.6v3.1M8 11.4v.2"/>',
    "stale": '<circle cx="8" cy="8" r="6.25"/><path d="M8 4.5V8l2.4 1.6"/>',
    "check": '<path d="M3.6 8.4l2.9 2.9 5.9-6.3"/>',
    "cross": '<path d="M4.4 4.4l7.2 7.2M11.6 4.4l-7.2 7.2"/>',
    "minus": '<path d="M4 8h8"/>',
}
DOT_ICON = {"ok": "check", "bad": "cross", "warn": "warn", "none": "minus"}


def svg(name, cls="i"):
    return (f'<svg class="{cls}" viewBox="0 0 16 16" aria-hidden="true" fill="none" stroke="currentColor" '
            f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


def e(text):
    return html.escape(str(text), quote=True)


def pill(word, tone, icon=None, cls="pill"):
    return f'<span class="{cls} t-{tone}">{svg(icon or tone)}<span>{e(word)}</span></span>'


def html_lights(s, small=False):
    cls = "pill sm" if small else "pill"
    word, tone = LEVELS[s["level"]]
    out = [pill(word, tone, cls=cls)]
    pword, ptone = PAPER[s["paper"]]
    if s["paper_checked"] and not small:
        pword += " · independently checked"
    out.append(pill(pword, ptone, cls=cls))
    if s["caveats"]:
        out.append(pill("With caveats", "warn", "caveat", cls=cls + " flag"))
    if s["stale"] or s["paper_stale"]:
        out.append(pill("Stale tracers", "none", "stale", cls=cls + " flag"))
    return "".join(out)


def write_html(record, status, current):
    repo, paper = record["repository"], record["paper"]
    blob = lambda p: f"{repo}/blob/main/{p}"
    last = max(t["date"] for t in record["tracers"]).isoformat()
    tiles = []
    for r in record["results"]:
        s = status[r["id"]]
        tiles.append(
            f'<a class="tile" href="#{e(r["id"])}"><span class="rid">{e(r["id"])}</span>'
            f'<span class="ttl">{e(r["title"])}</span><span class="lights">{html_lights(s, small=True)}</span></a>')
    sections = []
    for r in record["results"]:
        s = status[r["id"]]
        facts = [f'<div><dt>{e(paper["short"])}</dt><dd>{e(r["published"])}</dd></div>']
        if s["ours"]:
            facts.append(f'<div><dt>Ours</dt><dd>{e(s["ours"])}</dd></div>')
        trail = []
        for t in s["tracers"]:
            res = t["results"][r["id"]]
            tone = OUTCOME_TONE[res["outcome"]]
            bits = [f'<p class="th"><span class="chk">{e((t.get("title") or t["check"]).capitalize())}</span>'
                    f'<span class="out t-{tone}">{e(res["outcome"])}</span>'
                    f'<span class="tag">{"independent" if t["independent"] else "not independent"}</span>'
                    + ('<span class="tag t-none">' + svg("stale") + 'stale</span>' if t["_stale"][r["id"]] else "") + "</p>",
                    f'<p class="meta">{e(t["by"])} · <span class="nw">{t["date"].isoformat()}</span> · '
                    f'<a class="mono" href="{e(repo)}/commit/{e(t["commit"])}">{e(t["commit"])}</a></p>']
            if res.get("criterion"):
                bits.append(f'<p class="crit"><span>Criterion</span> {e(res["criterion"])}</p>')
            for text in (res.get("note"), t.get("summary")):
                if text:
                    bits.append(f'<p class="note">{e(text)}</p>')
            cav = t.get("caveats", []) + res.get("caveats", [])
            if t["_stale"][r["id"]]:
                cav = cav + [f"Stale: {', '.join(t['_stale'][r['id']])} changed since this check."]
            if cav:
                bits.append('<ul class="cav">' + "".join(f"<li>{svg('caveat')}{e(c)}</li>" for c in cav) + "</ul>")
            links = []
            if t.get("report"):
                links.append(f'<a href="{e(blob(t["report"]))}">Report</a>')
            if t.get("issue"):
                links.append(f'<a href="{e(repo)}/issues/{t["issue"]}">Issue #{t["issue"]}</a>')
            if links:
                bits.append('<p class="links">' + "".join(links) + "</p>")
            trail.append(f'<li class="tracer" id="{e(t["id"])}"><span class="dot t-{tone}">{svg(DOT_ICON[tone])}</span>'
                         f'<div>{"".join(bits)}</div></li>')
        body = [f'<article class="result" id="{e(r["id"])}">',
                f'<header><span class="rid big">{e(r["id"])}</span><h2>{e(r["title"])}</h2></header>',
                f'<div class="lights">{html_lights(s)}</div>',
                f'<dl class="facts">{"".join(facts)}</dl>']
        if s["paper_note"]:
            body.append(f'<p class="pnote">{e(s["paper_note"])}</p>')
        if s["caveats"]:
            body.append('<div class="setcav"><p>Caveats on the checks that set the light</p><ul class="cav">'
                        + "".join(f'<li>{svg("caveat")}<span><a href="#{e(t["id"])}">{e(t["check"])}, '
                                  f'{e(t["short"])}</a>: {e(c)}</span></li>' for t, c in s["caveats"])
                        + "</ul></div>")
        if trail:
            body.append(f'<h3>Tracers <span>newest first</span></h3><ol class="trail">{"".join(trail)}</ol>')
        else:
            body.append('<p class="empty">No checks yet.</p>')
        if r.get("page"):
            body.append(f'<p class="more"><a href="{e(blob(r["page"]))}">Full result page</a></p>')
        body.append("</article>")
        sections.append("".join(body))

    legend_rows = [
        ("ok", "Reproduced", "The latest counting re-run and the latest counting re-derivation both matched."),
        ("part", "Re-run matched or re-derived matched", "One of the two has matched; the other has not been done."),
        ("none", "Computed by the explainer only", "No independent re-run or re-derivation counts yet."),
        ("bad", "Differs", "The latest counting re-run or re-derivation differs."),
        ("none", "Not started", "The explainer has not computed the result yet."),
    ]
    legend = "".join(f'<li>{pill(w, tone)}<span>{e(d)}</span></li>' for tone, w, d in legend_rows)
    checksums = "".join(f'<li><span class="mono">{e(p)}</span> <span class="mono faint">{h[:8]}</span></li>'
                        for p, h in sorted(current.items()))
    page = TEMPLATE.format(
        authors=e(paper["authors"]), title=e(paper["title"]), journal=e(paper["journal"]),
        arxiv=e(paper["arxiv"]), subject=e(paper["subject"]), repo=e(repo), last=last,
        rules=e(blob(RULES_ANCHOR)), status_yaml=e(blob(STATUS_YAML)), status_md=e(blob(OUT_MD)),
        scoresheet=e(blob(OUT_SHEET)),
        tiles="".join(tiles), sections="".join(sections), legend=legend, checksums=checksums,
        brand=svg("ok", "brand-i"))
    with open(path(OUT_HTML), "w") as f:
        f.write(page)


TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Retrace status</title>
<meta name="description" content="How far the results of {authors} have been independently checked, with a tracer for every check.">
<!-- Generated by tools/status_page.py from results/status.yaml. Do not edit; run `dvc repro status`. -->
<style>
:root {{
  --bg: #faf9f6; --card: #ffffff; --text: #1d1d1b; --muted: #5f5e5a; --faint: #8a8984; --line: #e5e3dc;
  --link: #1f5a9e;
  --ok-fg: #2e6b1f; --ok-bg: #e7f2df; --part-fg: #1f5a9e; --part-bg: #e5eefa; --warn-fg: #7a4e00; --warn-bg: #fbefd6;
  --bad-fg: #a3291f; --bad-bg: #fbe7e4; --none-fg: #5f5e5a; --none-bg: #efeee9;
  --serif: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif;
  --sans: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  color-scheme: light dark;
}}
@media (prefers-color-scheme: dark) {{
  :root {{
    --bg: #141413; --card: #1c1c1a; --text: #ecebe6; --muted: #b4b2a9; --faint: #8a8984; --line: #33322e;
    --link: #93bdf0;
    --ok-fg: #a3d68c; --ok-bg: #1e3217; --part-fg: #9cc3f0; --part-bg: #16283f; --warn-fg: #f0c46b; --warn-bg: #382a0d;
    --bad-fg: #f29a90; --bad-bg: #3d1915; --none-fg: #c4c2b9; --none-bg: #2a2a27;
  }}
}}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: var(--bg); color: var(--text); font: 16px/1.6 var(--sans); }}
a {{ color: var(--link); text-decoration: none; }} a:hover {{ text-decoration: underline; }}
.wrap {{ max-width: 860px; margin: 0 auto; padding: 0 16px; }}
.top {{ border-bottom: 1px solid var(--line); }}
.top .wrap {{ display: flex; align-items: center; justify-content: space-between; height: 56px; gap: 16px; }}
.brand {{ display: flex; align-items: center; gap: 8px; color: var(--text); font-weight: 600; letter-spacing: .01em; }}
.brand-i {{ width: 22px; height: 22px; color: var(--ok-fg); }}
.top nav {{ display: flex; gap: 18px; font-size: 14px; }}
.hero {{ padding: 40px 0 8px; }}
.eyebrow {{ margin: 0; color: var(--muted); font-size: 13px; letter-spacing: .06em; text-transform: uppercase; }}
h1 {{ font: 500 40px/1.15 var(--serif); margin: 6px 0 8px; }}
.paper {{ margin: 0 0 14px; color: var(--muted); }} .paper cite {{ font-style: italic; color: var(--text); }}
.lede {{ margin: 0; max-width: 680px; }}
.tiles {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 12px; margin: 28px 0 8px; }}
.tile {{ display: flex; flex-direction: column; gap: 8px; padding: 14px 16px; background: var(--card); border: 1px solid var(--line); border-radius: 12px; color: var(--text); }}
.tile:hover {{ text-decoration: none; border-color: var(--faint); }}
.ttl {{ font-weight: 500; line-height: 1.35; }}
.lights {{ display: flex; flex-wrap: wrap; gap: 6px; }}
.rid {{ font: 600 13px/1 var(--mono); color: var(--muted); }}
.rid.big {{ font-size: 15px; padding: 5px 8px; border: 1px solid var(--line); border-radius: 6px; }}
.pill {{ display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px 4px 8px; border-radius: 999px; font-size: 14px; font-weight: 500; line-height: 1.3; }}
.pill.sm {{ font-size: 12.5px; padding: 3px 9px 3px 7px; }}
.i {{ width: 16px; height: 16px; flex: none; }}
.t-ok {{ color: var(--ok-fg); background: var(--ok-bg); }} .t-part {{ color: var(--part-fg); background: var(--part-bg); }}
.t-warn {{ color: var(--warn-fg); background: var(--warn-bg); }} .t-bad {{ color: var(--bad-fg); background: var(--bad-bg); }}
.t-none {{ color: var(--none-fg); background: var(--none-bg); }}
.result {{ background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 22px 24px; margin: 20px 0; scroll-margin-top: 16px; }}
.result header {{ display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }}
h2 {{ font: 500 24px/1.25 var(--serif); margin: 0; }}
.facts {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 10px 24px; margin: 18px 0 0; }}
.facts dt {{ font-size: 12px; letter-spacing: .06em; text-transform: uppercase; color: var(--muted); }}
.facts dd {{ margin: 2px 0 0; }}
.pnote {{ margin: 10px 0 0; color: var(--muted); font-size: 15px; }}
h3 {{ font-size: 15px; font-weight: 600; margin: 24px 0 10px; }} h3 span {{ font-weight: 400; color: var(--faint); margin-left: 6px; }}
.trail {{ list-style: none; margin: 0; padding: 0; }}
.tracer {{ position: relative; display: grid; grid-template-columns: 28px minmax(0, 1fr); gap: 12px; padding-bottom: 18px; scroll-margin-top: 16px; }}
.tracer:not(:last-child)::before {{ content: ""; position: absolute; left: 13.5px; top: 30px; bottom: 2px; border-left: 2px dotted var(--faint); }}
.dot {{ width: 28px; height: 28px; border-radius: 50%; display: grid; place-items: center; }}
.dot .i {{ width: 15px; height: 15px; }}
.tracer p {{ margin: 0; }}
.th {{ display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding-top: 2px; }}
.chk {{ font-weight: 600; }}
.out {{ font-size: 13px; font-weight: 500; padding: 1px 8px; border-radius: 999px; }}
.tag {{ display: inline-flex; align-items: center; gap: 4px; font-size: 12px; color: var(--muted); border: 1px solid var(--line); border-radius: 999px; padding: 0 8px; }}
.tag .i {{ width: 12px; height: 12px; }}
.meta {{ color: var(--muted); font-size: 14px; margin-top: 2px !important; }}
.crit, .note {{ font-size: 14.5px; margin-top: 6px !important; }}
.crit span {{ font-size: 12px; letter-spacing: .05em; text-transform: uppercase; color: var(--muted); margin-right: 4px; }}
.cav {{ list-style: none; margin: 8px 0 0; padding: 0; font-size: 14px; color: var(--warn-fg); }}
.cav li {{ display: flex; gap: 6px; align-items: flex-start; margin-top: 4px; }} .cav .i {{ margin-top: 3px; width: 14px; height: 14px; }}
.setcav {{ margin: 16px 0 0; padding: 12px 14px; border-radius: 10px; background: var(--warn-bg); }}
.setcav p {{ margin: 0; font-size: 12px; letter-spacing: .05em; text-transform: uppercase; color: var(--warn-fg); }}
.setcav .cav {{ margin-top: 4px; }} .setcav a {{ color: inherit; text-decoration: underline; }}
.links {{ display: flex; gap: 14px; font-size: 14px; margin-top: 8px !important; }}
.more {{ margin: 6px 0 0; font-size: 15px; }} .empty {{ color: var(--muted); margin: 16px 0 0; }}
.mono {{ font-family: var(--mono); font-size: .9em; }} .nw {{ white-space: nowrap; }} .faint {{ color: var(--faint); }}
.legend {{ margin: 36px 0 12px; }}
.legend h2 {{ font-size: 22px; margin-bottom: 10px; }}
.legend ul {{ list-style: none; padding: 0; margin: 0; display: grid; gap: 10px; }}
.legend li {{ display: grid; grid-template-columns: minmax(0, 300px) minmax(0, 1fr); gap: 12px; align-items: center; }}
.legend li .pill {{ justify-self: start; }}
.legend p {{ max-width: 720px; }}
footer {{ border-top: 1px solid var(--line); margin-top: 40px; padding: 20px 0 40px; color: var(--muted); font-size: 14px; }}
footer ul {{ list-style: none; padding: 0; margin: 8px 0 12px; display: grid; gap: 2px; }}
@media (max-width: 560px) {{
  h1 {{ font-size: 32px; }} h2 {{ font-size: 21px; }} .result {{ padding: 18px 16px; }} .legend li {{ grid-template-columns: 1fr; gap: 4px; }}
  .top nav a:first-child {{ display: none; }}
}}
</style>
</head>
<body>
<header class="top"><div class="wrap">
  <a class="brand" href="{repo}">{brand}Retrace</a>
  <nav><a href="{rules}">How the lights are set</a><a href="{repo}">Repository</a></nav>
</div></header>
<main class="wrap">
<section class="hero">
  <p class="eyebrow">Status of a published result</p>
  <h1>{authors}</h1>
  <p class="paper"><cite>{title}</cite>, {journal} · <a href="https://arxiv.org/abs/{arxiv}">arXiv:{arxiv}</a></p>
  <p class="lede">{subject}. Each light is computed from <em>tracers</em>, the records of individual checks, by
  <a href="{rules}">fixed rules</a>. The lights say how far a result has been checked, not whether it is right.
  Last check recorded: {last}.</p>
</section>
<nav class="tiles" aria-label="Results">{tiles}</nav>
{sections}
<section class="legend">
  <h2>How the lights are set</h2>
  <ul>{legend}</ul>
  <p>A check counts when it was run by someone independent of the explainer, it completed, and it is not stale.
  A tracer goes stale when an output it checked has changed since; it stops counting until someone checks again.
  "With caveats" means a check that sets the light recorded a limit, such as not being fully blind.
  Against the paper, the light is the outcome of the comparison registered before the data existed.
  <a href="{rules}">Full rules</a>.</p>
</section>
</main>
<footer><div class="wrap">
  Generated from <a href="{status_yaml}">results/status.yaml</a> by <code>tools/status_page.py</code>
  (also as <a href="{status_md}">Markdown</a>). The <a href="{scoresheet}">score sheet</a> lists every check and
  every mistake caught in full. Output checksums now:
  <ul>{checksums}</ul>
  Text and data CC BY 4.0. Software MIT.
</div></footer>
</body>
</html>
"""


# ---------------------------------------------------------------- history check

def verify_history(record):
    """Check that each tracer's recorded checksums are those in dvc.lock at its commit, and that today's files
    have the md5 that dvc.lock records (so plain md5 here means the same as DVC's)."""
    def lock_at(commit):
        text = subprocess.run(["git", "show", f"{commit}:dvc.lock"], cwd=ROOT, capture_output=True, text=True,
                              check=True).stdout
        lock = yaml.safe_load(text)
        return {o["path"]: o["md5"] for s in lock["stages"].values() for o in s.get("outs", []) if "md5" in o}
    failures = 0
    for t in record["tracers"]:
        at = lock_at(t["commit"])
        for p, h in t["outputs"].items():
            ok = at.get(p) == h
            failures += not ok
            print(f"{'PASS' if ok else 'FAIL'} {t['id']}: {p} at {t['commit']} = {h[:8]} (dvc.lock: {str(at.get(p))[:8]})")
    with open(path("dvc.lock")) as f:
        now = {o["path"]: o["md5"] for s in yaml.safe_load(f)["stages"].values() for o in s.get("outs", []) if "md5" in o}
    for p in sorted(files_read(record)):
        ok = now.get(p) == md5(p)
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'} current {p}: file md5 equals dvc.lock")
    return failures


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--verify-history", action="store_true", help="check tracer checksums against git history")
    args = ap.parse_args()
    with open(path(STATUS_YAML)) as f:
        record = yaml.safe_load(f)
    try:
        validate(record)
        status, current = evaluate(record)
    except Problem as exc:
        sys.exit(f"status.yaml: {exc}")
    write_md(record, status, current)
    write_html(record, status, current)
    write_sheet(record, status)
    for r in record["results"]:
        s = status[r["id"]]
        print(f"{r['id']}: {s['level']}{' (with caveats)' if s['caveats'] else ''}; paper: {s['paper']}"
              f"{' (independently checked)' if s['paper_checked'] else ''}; stale tracers: {len(s['stale'])}")
    if args.verify_history:
        failures = verify_history(record)
        print(f"{failures} failure(s)")
        sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
