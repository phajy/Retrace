"""Check that the files a re-derivation may read first quote no number measured from the data and no outcome.

A re-derivation reads only the files in `verification/method-files.txt` before its phase 1 commit. This script
scans the prose files in that list (.md and .yaml, and the list itself) for

1. numbers from the pipeline's outputs: every number in the JSON and CSV files that `dvc.yaml` lists as outputs,
   plus the JSON files of answers and check requests under `results/`. Synthetic self-tests (keys containing
   "self_test") and frequency-grid columns of the lag tables (names starting with "f_") are left out, because they
   do not come from the data, and so are our digitisations of F09's figure, which are published values. A number counts as quoted when it appears in one of the forms a person would write:
   * a decimal with at least 3 significant digits, rounded to 1, 2 or 3 decimals (328.6, 16.79, 0.391);
   * a whole number of 4 or more digits, with or without thousands separators (309,154), except multiples of 100
     and years (1900-2100), which are usually parameters or dates;
   * a mantissa with at least 2 significant digits and its power of ten (5.9e-4, 1.34×10⁻³);
   * a pair "a ± b" whose two numbers, both with at least 2 significant digits, match an output rounded to
     0-3 decimals (+81 ± 15);
2. outcome words ("agrees", "matches", "differs", "reproduced", ...) in a line that names a result (R1, R2, R3).

It cannot catch a paraphrase ("the lag changes sign just below a millihertz"), so each verifier's account of what it
saw before its phase 1 commit stays the backstop.

Writes results/leak_check.json. Exits with status 1, naming each file, line and match, if anything is found.
"""
from __future__ import annotations

import csv
import glob
import json
import math
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
METHOD_LIST = "verification/method-files.txt"
OUT = "results/leak_check.json"
PROSE = (".md", ".yaml", ".yml", "method-files.txt")
EXTRA_SOURCES = ("results/answers/*/*.json", "results/checks/*/*.json")
SKIP_KEY = re.compile(r"self_test", re.I)
SKIP_SOURCE = re.compile(r"digitis")  # our readings of F09's figure: published values, not ours
SKIP_COLUMN = re.compile(r"^f_")
OUTCOME = re.compile(r"agrees, with differences|does not agree|\bagree[sd]?\b|\breproduced\b|\bmatch(?:es|ed)?\b"
                     r"|\bdiffer(?:s|ed)?\b|could not complete", re.I)
RESULT_REF = re.compile(r"\bR[123]\b")
SUPERSCRIPT = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")


def method_files(root=ROOT):
    """All paths the list names (globs expanded), and the prose files among them, which are scanned."""
    listed = []
    for line in (root / METHOD_LIST).read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        hits = sorted(glob.glob(str(root / line)))
        if not hits:
            raise SystemExit(f"{METHOD_LIST}: '{line}' matches no file")
        listed += [str(Path(h).relative_to(root)) for h in hits]
    return listed, [p for p in listed if p.endswith(PROSE)]


def output_files(root=ROOT):
    """The JSON and CSV files dvc.yaml lists as outputs, and the extra sources, that exist."""
    stages = yaml.safe_load((root / "dvc.yaml").read_text())["stages"]
    paths = set()
    for stage in stages.values():
        for kind in ("outs", "metrics", "plots"):
            for entry in stage.get(kind, []):
                p = entry if isinstance(entry, str) else next(iter(entry))
                if p.endswith((".json", ".csv")) and p != OUT and not SKIP_SOURCE.search(p) and (root / p).is_file():
                    paths.add(p)
    for pattern in EXTRA_SOURCES:
        paths.update(str(Path(h).relative_to(root)) for h in glob.glob(str(root / pattern)))
    return sorted(paths)


def numbers_in(path, root=ROOT):
    """Every number in a JSON or CSV output, except synthetic self-tests and frequency-grid columns."""
    vals = []
    if path.endswith(".json"):
        def walk(o, skip=False):
            if isinstance(o, dict):
                for k, v in o.items():
                    walk(v, skip or bool(SKIP_KEY.search(str(k))))
            elif isinstance(o, list):
                for v in o:
                    walk(v, skip)
            elif isinstance(o, (int, float)) and not isinstance(o, bool) and not skip:
                vals.append(o)
        walk(json.loads((root / path).read_text()))
    else:
        lines = [l for l in (root / path).read_text().splitlines() if not l.startswith("#")]
        for row in csv.DictReader(lines):
            for col, cell in row.items():
                if col and not SKIP_COLUMN.match(col):
                    try:
                        vals.append(float(cell))
                    except (TypeError, ValueError):
                        pass
    return [v for v in vals if math.isfinite(v) and v != 0]


def sig_digits(s):
    """Significant digits as written, not counting leading zeros or trailing zeros after a decimal point (so 1.000,
    7.0 and 18.0 count as parameters or round values, not as precise numbers)."""
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return len(s.replace(".", "").replace("-", "").lstrip("0"))


def forms(values):
    """The written forms of the output numbers that count as quoting them."""
    dec, whole, sci, loose = set(), set(), set(), set()
    for v in values:
        a = abs(v)
        for d in (0, 1, 2, 3):
            loose.add(f"{a:.{d}f}")
        for d in (1, 2, 3):
            s = f"{a:.{d}f}"
            if sig_digits(s) >= 3:
                dec.add(s)
        if a >= 1000:
            whole.add(str(round(a)))
        if a < 0.01 or a >= 1e4:
            e = math.floor(math.log10(a))
            m = a / 10 ** e
            for d in (1, 2):
                sci.add((f"{m:.{d}f}", e))
    whole = {w for w in whole if int(w) % 100 and not 1900 <= int(w) <= 2100}
    return dec, whole, sci, loose


def normalise(text):
    """Join thousands separators (comma, thin, narrow or ordinary space) inside numbers."""
    return re.sub(r"(?<=\d)[,    ](?=\d{3}(?!\d))", "", text)


DECIMAL = re.compile(r"(?<![\d.])(\d+\.\d+)(?!\d)")
WHOLE = re.compile(r"(?<![\d.])(\d{4,})(?![\d.])")
SCI = re.compile(r"(?<![\d.])(\d+\.\d+)\s*(?:[eE]|×\s*10\^?)([-+−]?\d+|[⁻⁺]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+)")
PLUSMINUS = re.compile(r"(\d+(?:\.\d+)?)\s*±\s*(\d+(?:\.\d+)?)")


def scan_text(text, number_forms):
    """(line number, what matched, why) for every match in one file's text."""
    dec, whole, sci, loose = number_forms
    hits = []
    for i, raw in enumerate(text.splitlines(), 1):
        line = normalise(raw)
        for m in SCI.finditer(line):
            exp = int(m.group(2).translate(SUPERSCRIPT).replace("−", "-"))
            if sig_digits(m.group(1)) >= 2 and (m.group(1), exp) in sci:
                hits.append((i, m.group(0), "an output number, in scientific notation"))
        rest = SCI.sub(" ", line)
        for m in DECIMAL.finditer(rest):
            if m.group(1) in dec:
                hits.append((i, m.group(1), "an output number"))
        for m in WHOLE.finditer(rest):
            if m.group(1) in whole:
                hits.append((i, m.group(1), "an output number (whole)"))
        for m in PLUSMINUS.finditer(rest):
            a, b = m.group(1), m.group(2)
            if sig_digits(a) >= 2 and sig_digits(b) >= 2 and a in loose and b in loose:
                hits.append((i, m.group(0), "a value and error matching an output"))
        if RESULT_REF.search(raw) and OUTCOME.search(raw):
            hits.append((i, OUTCOME.search(raw).group(0), "an outcome word in a line that names a result"))
    return hits


def main():
    listed, scanned = method_files()
    sources = output_files()
    values = [v for p in sources for v in numbers_in(p)]
    nf = forms(values)
    hits = [{"file": f, "line": i, "match": m, "why": why}
            for f in scanned for i, m, why in scan_text((ROOT / f).read_text(), nf)]
    report = {
        "what": "Numbers from the outputs, or outcomes, quoted in the files a re-derivation may read first "
                "(verification/method-files.txt). Made by tools/leak_check.py.",
        "files_listed": len(listed),
        "files_scanned": scanned,
        "number_sources": sources,
        "n_numbers": len(values),
        "n_hits": len(hits),
        "hits": hits,
    }
    (ROOT / OUT).write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    for h in hits:
        print(f"LEAK {h['file']}:{h['line']}: '{h['match']}' ({h['why']})")
    print(f"leak check: {len(scanned)} files scanned, {len(values)} output numbers, {len(hits)} found")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
