"""Automated test equipment (ATE) result handling.

Reads die-level parametric test results, checks every value against its test
limits, assigns a bin to each die and reports yield. Bad data entries
(non-numeric values, duplicates, unknown tests) are reported, not ignored.
"""
import csv
from collections import Counter, defaultdict
from dataclasses import dataclass, field

PASS_BIN = 1
INCOMPLETE_BIN = 99


@dataclass
class TestLimit:
    name: str
    lo: float
    hi: float
    fail_bin: int


@dataclass
class Die:
    wafer: str
    x: int
    y: int
    bin: int = PASS_BIN
    failed_test: str = ""
    values: dict = field(default_factory=dict)

    @property
    def passed(self):
        return self.bin == PASS_BIN


def load_limits(path):
    with open(path, newline="") as f:
        return {r["test"]: TestLimit(r["test"], float(r["lo"]), float(r["hi"]), int(r["fail_bin"]))
                for r in csv.DictReader(f)}


def read_results(path, limits):
    """Return (dies, data_errors). Columns: wafer_id,x,y,test,value."""
    raw = defaultdict(dict)
    errors = []
    with open(path, newline="") as f:
        for line_no, r in enumerate(csv.DictReader(f), start=2):
            key = (r["wafer_id"], int(r["x"]), int(r["y"]))
            test = r["test"]
            if test not in limits:
                errors.append(f"line {line_no}: unknown test '{test}'")
                continue
            try:
                value = float(r["value"])
            except ValueError:
                errors.append(f"line {line_no}: value '{r['value']}' is not a number")
                continue
            if test in raw[key]:
                errors.append(f"line {line_no}: duplicate {test} for die {key}")
                continue
            raw[key][test] = value
    dies = [bin_die(Die(w, x, y, values=vals), limits) for (w, x, y), vals in raw.items()]
    return dies, errors


def bin_die(die, limits):
    """First failing test (in limits order) sets the bin; missing tests -> bin 99."""
    for name, lim in limits.items():
        if name not in die.values:
            die.bin, die.failed_test = INCOMPLETE_BIN, name
            return die
        if not lim.lo <= die.values[name] <= lim.hi:
            die.bin, die.failed_test = lim.fail_bin, name
            return die
    die.bin, die.failed_test = PASS_BIN, ""
    return die


def summary(dies):
    """Per-wafer yield and bin Pareto (largest fail bin first)."""
    by_wafer = defaultdict(list)
    for d in dies:
        by_wafer[d.wafer].append(d)
    out = {}
    for wafer, ds in sorted(by_wafer.items()):
        fails = Counter(d.bin for d in ds if not d.passed)
        out[wafer] = {
            "dies": len(ds),
            "good": sum(d.passed for d in ds),
            "yield_pct": round(100 * sum(d.passed for d in ds) / len(ds), 1),
            "bin_pareto": fails.most_common(),
        }
    return out
