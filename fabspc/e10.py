"""Equipment state log based on the SEMI E10 state model.

Checks a tool's state log for gaps and overlaps (bad log entries) and works
out time in each state, equipment availability, MTBF and MTTR.
"""
import csv
from collections import defaultdict
from datetime import datetime

STATES = {"PRODUCTIVE", "STANDBY", "ENGINEERING",
          "SCHEDULED_DOWN", "UNSCHEDULED_DOWN", "NON_SCHEDULED"}
UP_STATES = {"PRODUCTIVE", "STANDBY", "ENGINEERING"}


def read_log(path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    return [{"tool": r["tool"], "state": r["state"], "note": r.get("note", ""),
             "start": datetime.fromisoformat(r["start"]), "end": datetime.fromisoformat(r["end"])}
            for r in rows]


def check_log(entries):
    """Problems a technician must fix before the log is trusted."""
    problems = []
    by_tool = defaultdict(list)
    for e in entries:
        if e["state"] not in STATES:
            problems.append(f"{e['tool']} {e['start']}: unknown state '{e['state']}'")
        if e["end"] <= e["start"]:
            problems.append(f"{e['tool']} {e['start']}: end is not after start")
        by_tool[e["tool"]].append(e)
    for tool, es in by_tool.items():
        es.sort(key=lambda e: e["start"])
        for a, b in zip(es, es[1:]):
            if b["start"] > a["end"]:
                problems.append(f"{tool}: gap from {a['end']} to {b['start']}")
            elif b["start"] < a["end"]:
                problems.append(f"{tool}: overlap at {b['start']}")
    return problems


def metrics(entries, tool):
    es = [e for e in entries if e["tool"] == tool]
    hours = defaultdict(float)
    for e in es:
        hours[e["state"]] += (e["end"] - e["start"]).total_seconds() / 3600
    total = sum(hours.values())
    scheduled = total - hours["NON_SCHEDULED"]
    up = sum(hours[s] for s in UP_STATES)
    failures = sum(1 for e in es if e["state"] == "UNSCHEDULED_DOWN")
    return {
        "hours": {s: round(hours[s], 2) for s in sorted(STATES)},
        "availability_pct": round(100 * up / scheduled, 1) if scheduled else 0.0,
        "failures": failures,
        "mtbf_h": round(hours["PRODUCTIVE"] / failures, 2) if failures else None,
        "mttr_h": round(hours["UNSCHEDULED_DOWN"] / failures, 2) if failures else None,
    }
