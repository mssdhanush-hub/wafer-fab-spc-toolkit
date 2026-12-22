"""Post-PM requalification gate.

After preventive maintenance a tool runs qualification wafers. The tool goes
back to production only if every qual result is inside spec AND the record is
signed by the technician and checked by a second, different person.
"""
import csv
from dataclasses import dataclass, field


@dataclass
class QualResult:
    param: str
    value: float
    lo: float
    hi: float

    @property
    def passed(self):
        return self.lo <= self.value <= self.hi


@dataclass
class QualRecord:
    tool: str
    pm_id: str
    results: list = field(default_factory=list)
    technician: str = ""
    verifier: str = ""

    def failures(self):
        return [r for r in self.results if not r.passed]

    def decision(self):
        """(RELEASE | HOLD, reasons)."""
        reasons = [f"{r.param} = {r.value} outside {r.lo}-{r.hi}" for r in self.failures()]
        if not self.results:
            reasons.append("no qualification results recorded")
        if not self.technician:
            reasons.append("technician sign-off missing")
        if not self.verifier:
            reasons.append("second-person verification missing")
        elif self.verifier == self.technician:
            reasons.append("verifier must be a different person from the technician")
        return ("HOLD" if reasons else "RELEASE"), reasons


def load(path, tool, pm_id, technician="", verifier=""):
    """CSV columns: param,value,lo,hi."""
    with open(path, newline="") as f:
        results = [QualResult(r["param"], float(r["value"]), float(r["lo"]), float(r["hi"]))
                   for r in csv.DictReader(f)]
    return QualRecord(tool, pm_id, results, technician, verifier)
