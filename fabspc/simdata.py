"""Generate the simulated data in data/ (fixed seed, so it is repeatable)."""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

LIMITS = [  # test, lo, hi, fail_bin
    ("VTH_V", 0.40, 0.60, 2),
    ("IDSAT_UA", 450, 650, 3),
    ("ILEAK_NA", 0, 10, 4),
]
RADIUS = 7


def _good_values(rng):
    return {"VTH_V": rng.gauss(0.50, 0.025), "IDSAT_UA": rng.gauss(550, 25), "ILEAK_NA": abs(rng.gauss(2, 1))}


def _fail(values, rng):
    test = rng.choice(["VTH_V", "IDSAT_UA", "ILEAK_NA"])
    values[test] = {"VTH_V": 0.66, "IDSAT_UA": 410.0, "ILEAK_NA": 25.0}[test]
    return values


def wafer_dies():
    return [(x, y) for x in range(-RADIUS, RADIUS + 1) for y in range(-RADIUS, RADIUS + 1)
            if x * x + y * y <= RADIUS * RADIUS]


def write_all(out_dir="data", seed=7):
    rng = random.Random(seed)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    with open(out / "test_limits.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["test", "lo", "hi", "fail_bin"])
        w.writerows(LIMITS)

    cluster = {(x, y) for x in range(1, 4) for y in range(-2, 1)}
    with open(out / "ate_results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["wafer_id", "x", "y", "test", "value"])
        for wafer in ("W01", "W02"):
            for x, y in wafer_dies():
                vals = _good_values(rng)
                if wafer == "W01" and rng.random() < 0.05:
                    vals = _fail(vals, rng)
                if wafer == "W02" and ((x * x + y * y > 30 and rng.random() < 0.45) or (x, y) in cluster):
                    vals = _fail(vals, rng)
                for test, v in vals.items():
                    w.writerow([wafer, x, y, test, round(v, 4)])
        w.writerow(["W01", 0, 0, "VTH_V", "n/a"])        # a bad data entry, kept on purpose

    with open(out / "etch_rate_monitor.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["point", "date", "etch_rate_nm_min"])
        day = datetime(2026, 11, 1)
        for i in range(40):
            v = rng.gauss(250, 2.5) if i < 30 else rng.gauss(256, 2.5)
            if i == 20:
                v = 262.0
            w.writerow([i + 1, (day + timedelta(hours=12 * i)).date().isoformat(), round(v, 2)])

    plan = [("PRODUCTIVE", 10), ("STANDBY", 2), ("PRODUCTIVE", 9), ("UNSCHEDULED_DOWN", 3),
            ("PRODUCTIVE", 20), ("SCHEDULED_DOWN", 4), ("ENGINEERING", 2), ("PRODUCTIVE", 18),
            ("UNSCHEDULED_DOWN", 1.5), ("PRODUCTIVE", 22.5), ("STANDBY", 4), ("NON_SCHEDULED", 12),
            ("PRODUCTIVE", 24), ("UNSCHEDULED_DOWN", 2), ("PRODUCTIVE", 34)]
    notes = {"UNSCHEDULED_DOWN": "alarm - see fault log", "SCHEDULED_DOWN": "PM-2026-118",
             "ENGINEERING": "post-PM qual wafers", "NON_SCHEDULED": "no WIP"}
    with open(out / "e10_state_log.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tool", "start", "end", "state", "note"])
        t = datetime(2026, 12, 1, 7, 0)
        for state, h in plan:
            end = t + timedelta(hours=h)
            w.writerow(["ETCH-03", t.isoformat(), end.isoformat(), state, notes.get(state, "")])
            t = end

    for name, particles in (("qual_pass.csv", 12), ("qual_fail.csv", 34)):
        with open(out / name, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["param", "value", "lo", "hi"])
            w.writerows([("particle_adders", particles, 0, 20), ("etch_rate_nm_min", 251.3, 245, 255),
                         ("uniformity_pct", 2.1, 0, 3.0), ("base_pressure_mtorr", 0.8, 0, 1.0)])
    return out
