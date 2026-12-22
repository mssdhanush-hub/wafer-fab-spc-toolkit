"""Wafer map and defect pattern checks.

Draws a text wafer map from binned dies, compares edge and centre yield and
finds the largest cluster of failing dies. A pattern points the technician to
a cause: edge loss suggests clamp, edge-ring or uniformity problems; a tight
cluster suggests a particle, scratch or handling event.
"""
import math

EDGE_GAP_PCT = 15.0      # edge yield this far below centre -> edge pattern
CLUSTER_MIN_DIES = 5     # connected failing dies that count as a cluster


def render(dies):
    xs = [d.x for d in dies]
    ys = [d.y for d in dies]
    grid = {(d.x, d.y): d for d in dies}
    rows = []
    for y in range(max(ys), min(ys) - 1, -1):
        row = ""
        for x in range(min(xs), max(xs) + 1):
            d = grid.get((x, y))
            if d is None:
                row += " "
            elif d.passed:
                row += "."
            else:
                row += str(d.bin % 10) if d.bin < 99 else "?"
        rows.append(row.rstrip())
    return "\n".join(rows)


def _radius(dies):
    return max(math.hypot(d.x, d.y) for d in dies)


def zone_yield(dies, edge_fraction=0.75):
    """Yield (%) for centre and edge zones. Edge = outer part of the radius."""
    r_max = _radius(dies)
    zones = {"centre": [], "edge": []}
    for d in dies:
        zones["edge" if math.hypot(d.x, d.y) > edge_fraction * r_max else "centre"].append(d)
    return {z: round(100 * sum(d.passed for d in ds) / len(ds), 1) if ds else None
            for z, ds in zones.items()}


def largest_fail_cluster(dies):
    """Size of the biggest group of failing dies that touch side by side."""
    fails = {(d.x, d.y) for d in dies if not d.passed}
    seen, best = set(), 0
    for start in fails:
        if start in seen:
            continue
        stack, size = [start], 0
        seen.add(start)
        while stack:
            x, y = stack.pop()
            size += 1
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n in fails and n not in seen:
                    seen.add(n)
                    stack.append(n)
        best = max(best, size)
    return best


def patterns(dies):
    """List of suspected defect patterns with the first checks to make."""
    found = []
    zy = zone_yield(dies)
    if zy["centre"] is not None and zy["edge"] is not None and zy["centre"] - zy["edge"] >= EDGE_GAP_PCT:
        found.append(("EDGE", f"edge yield {zy['edge']}% vs centre {zy['centre']}%",
                      "check edge ring / clamp, chuck temperature and film uniformity"))
    cluster = largest_fail_cluster(dies)
    if cluster >= CLUSTER_MIN_DIES:
        found.append(("CLUSTER", f"{cluster} connected failing dies",
                      "check for particles, scratches and wafer handling (robot end effector)"))
    return found
