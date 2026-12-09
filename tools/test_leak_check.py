"""Tests for tools/leak_check.py. Run by the leak_check stage before the check itself.

Each test plants a number or an outcome in made-up text and checks that it is found, or checks that a parameter, a
published value or a date is not. The last tests check the real record: every file the list names exists, and every
scanned file and number source is a dependency of the leak_check stage, so that a change to any of them re-runs it.
"""
import json
import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leak_check as lc  # noqa: E402

FAILED = []


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILED.append(name)


def found(text, values):
    return [m for _, m, _ in lc.scan_text(text, lc.forms(values))]


# Numbers that count as quoted
check("decimal with 3 significant digits", found("The net exposure is 328.6 ks.", [328.5938]) == ["328.6"])
check("decimal rounded to 2 places", found("mean −16.79 s", [-16.78913]) == ["16.79"])
check("small decimal", found("ratio 0.391", [0.39127]) == ["0.391"])
check("thousands separator, comma", found("309,154 counts", [309154]) == ["309154"])
check("thousands separator, thin space", found("309 154 counts", [309154]) == ["309154"])
check("scientific notation, e", found("sign change at 5.9e-4 Hz", [5.93e-4]) == ["5.9e-4"])
check("scientific notation, ×10 with superscripts", found("at 5.9×10⁻⁴ Hz", [5.93e-4]) == ["5.9×10⁻⁴"])
check("value ± error, whole numbers", "81 ± 15" in found("mean +81 ± 15 s", [81.48, 15.29]))
check("outcome next to a result ID", found("R2 agrees, with differences.", []) == ["agrees, with differences"])

# Numbers and words that do not count
check("one significant digit is a parameter", found("threshold 0.4 c/s, range 7e-4 Hz", [0.4, 7e-4]) == [])
check("trailing zeros are not significant", found("BACKRAT = 1.000; SAS 18.0", [1.0, 18.0]) == [])
check("two significant digits are not checked alone", found("offset 0.39σ", [0.39]) == [])
check("multiples of 100 are left out", found("PI 10 000 eV", [10000]) == [])
check("years are left out", found("Fabian et al. 2009", [2009.0]) == [])
check("a published value ± error with a one-digit value", found("F09: −6 ± 18 s", [6.2, 18.1]) == [])
check("a number that is not an output", found("The net exposure is 328.6 ks.", [330.0]) == [])
check("outcome word without a result ID", found("A result is reproduced when both checks match.", []) == [])
check("placeholder result ID", found("for example \"Rn reproduced\"", []) == [])

# Which output numbers are read
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "s.json").write_text(json.dumps({"a": 12.345, "self_test_sign": {"lag": 29.81}, "flag": True}))
    (root / "t.csv").write_text("# comment\nf_mean_hz,lag_s\n0.000245,211.4\n")
    check("JSON numbers read, self-tests and booleans left out", lc.numbers_in("s.json", root) == [12.345])
    check("CSV numbers read, frequency columns left out", lc.numbers_in("t.csv", root) == [211.4])

# The real record
listed, scanned = lc.method_files()
check("every listed path exists", all((lc.ROOT / p).exists() for p in listed))
check("the prompt and the methodology are scanned",
      {"verification/PROMPT.md", "docs/METHODOLOGY.md", "verification/method-files.txt"} <= set(scanned))
check("no README in the list (it shows results)", "README.md" not in listed)
stage = yaml.safe_load((lc.ROOT / "dvc.yaml").read_text())["stages"].get("leak_check", {})
deps = set(stage.get("deps", []))
# DVC does not allow dvc.yaml as a dependency; a change to it changes the stage definitions instead.
check("every scanned file is a dependency of the stage", set(scanned) - {"dvc.yaml"} <= deps)
check("every number source is a dependency of the stage", set(lc.output_files()) <= deps)
check("the digitisations of F09 are not number sources",
      not any("digitis" in p for p in lc.output_files()))

if FAILED:
    print(f"{len(FAILED)} test(s) failed")
    sys.exit(1)
print("all leak-check tests passed")
