"""Out-of-control action plan (OCAP).

Turns SPC rule breaks into the actions a technician takes on shift, in order,
and decides whether the tool stays in production.
"""

OCAP = {
    1: ("DOWN", [
        "Stop the tool and set its state to UNSCHEDULED_DOWN",
        "Put the affected lot on hold and log the lot ID",
        "Re-measure the monitor wafer to rule out a metrology error",
        "Check the tool log for a recent PM, part change or recipe change",
        "Notify the process engineer before any restart",
    ]),
    2: ("WATCH", [
        "Re-measure the monitor wafer",
        "Check the metrology tool and sensor readings",
        "Increase monitor sampling to every lot until back in control",
        "Inform the process engineer at shift handover",
    ]),
    3: ("WATCH", [
        "Check for drift: consumable life, chamber seasoning, gas flow",
        "Increase monitor sampling to every lot until back in control",
        "Inform the process engineer at shift handover",
    ]),
    4: ("WATCH", [
        "Process has shifted: compare against the last PM and part changes",
        "Raise a ticket for engineering to review the centre line",
    ]),
}

_RANK = {"OK": 0, "WATCH": 1, "DOWN": 2}


def disposition(violations):
    """OK, WATCH or DOWN for the tool, from the worst rule broken."""
    worst = "OK"
    for v in violations:
        state = OCAP[v.rule][0]
        if _RANK[state] > _RANK[worst]:
            worst = state
    return worst


def actions(violations):
    """Ordered, de-duplicated list of actions for the rules broken."""
    out = []
    for rule in sorted({v.rule for v in violations}):
        for step in OCAP[rule][1]:
            if step not in out:
                out.append(step)
    return out
