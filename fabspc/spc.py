"""Statistical process control for tool monitor data.

Individuals / moving-range (I-MR) control limits, Western Electric run rules
and process capability (Cpk). This is what a technician looks at when a tool
monitor (etch rate, film thickness, particle count) is charted every shift.
"""
from dataclasses import dataclass
from statistics import mean, stdev

D2 = 1.128  # control-chart constant for a moving range of 2 points

RULES = {
    1: "1 point beyond 3 sigma",
    2: "2 of 3 points beyond 2 sigma on the same side",
    3: "4 of 5 points beyond 1 sigma on the same side",
    4: "8 points in a row on the same side of the centre line",
}


@dataclass
class Limits:
    centre: float
    ucl: float
    lcl: float
    sigma: float


@dataclass
class Violation:
    index: int
    rule: int
    description: str


def imr_limits(values):
    """Centre line and 3-sigma limits from the average moving range."""
    if len(values) < 2:
        raise ValueError("need at least 2 points to set control limits")
    moving_ranges = [abs(b - a) for a, b in zip(values, values[1:])]
    sigma = mean(moving_ranges) / D2
    centre = mean(values)
    return Limits(centre, centre + 3 * sigma, centre - 3 * sigma, sigma)


def western_electric(values, limits):
    """Return every point that breaks a Western Electric rule."""
    if limits.sigma <= 0:
        return []
    z = [(x - limits.centre) / limits.sigma for x in values]
    found = []
    for i, zi in enumerate(z):
        if abs(zi) > 3:
            found.append(Violation(i, 1, RULES[1]))
        for rule, window, needed, threshold in ((2, 3, 2, 2), (3, 5, 4, 1)):
            if i < window - 1:
                continue
            recent = z[i - window + 1:i + 1]
            for side in (1, -1):
                if side * zi > threshold and sum(1 for q in recent if side * q > threshold) >= needed:
                    found.append(Violation(i, rule, RULES[rule]))
                    break
        if i >= 7:
            run = z[i - 7:i + 1]
            if all(q > 0 for q in run) or all(q < 0 for q in run):
                found.append(Violation(i, 4, RULES[4]))
    return found


def first_violations(violations):
    """First point that broke each rule (what the technician acts on)."""
    first = {}
    for v in violations:
        first.setdefault(v.rule, v)
    return [first[r] for r in sorted(first)]


def cpk(values, lsl, usl):
    """Process capability against the spec limits."""
    if len(values) < 2:
        raise ValueError("need at least 2 points for Cpk")
    m, s = mean(values), stdev(values)
    if s == 0:
        return float("inf")
    return min(usl - m, m - lsl) / (3 * s)
