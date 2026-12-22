"""Command line: python -m fabspc <command> ..."""
import argparse
import csv

from . import ate, e10, ocap, qual, simdata, spc, wafermap


def cmd_spc(a):
    with open(a.file, newline="") as f:
        values = [float(r[a.column]) for r in csv.DictReader(f)]
    base = values[:a.baseline] if a.baseline else values
    lim = spc.imr_limits(base)
    print(f"Centre {lim.centre:.2f}  UCL {lim.ucl:.2f}  LCL {lim.lcl:.2f}  (limits from {len(base)} points)")
    if a.lsl is not None and a.usl is not None:
        print(f"Cpk {spc.cpk(base, a.lsl, a.usl):.2f}")
    found = spc.western_electric(values, lim)
    for v in spc.first_violations(found):
        print(f"  point {v.index + 1}: rule {v.rule} - {v.description}")
    state = ocap.disposition(found)
    print(f"Tool disposition: {state}")
    for i, step in enumerate(ocap.actions(found), 1):
        print(f"  {i}. {step}")


def cmd_ate(a):
    limits = ate.load_limits(a.limits)
    dies, errors = ate.read_results(a.results, limits)
    for e in errors:
        print(f"DATA ERROR {e}")
    for wafer, s in ate.summary(dies).items():
        print(f"{wafer}: {s['good']}/{s['dies']} good, yield {s['yield_pct']}%, fail bins {s['bin_pareto']}")
        wdies = [d for d in dies if d.wafer == wafer]
        if a.map:
            print(wafermap.render(wdies))
        for name, detail, check in wafermap.patterns(wdies):
            print(f"  PATTERN {name}: {detail} -> {check}")


def cmd_e10(a):
    entries = e10.read_log(a.log)
    for p in e10.check_log(entries):
        print(f"LOG PROBLEM {p}")
    for tool in sorted({e["tool"] for e in entries}):
        m = e10.metrics(entries, tool)
        print(f"{tool}: availability {m['availability_pct']}%, failures {m['failures']}, "
              f"MTBF {m['mtbf_h']} h, MTTR {m['mttr_h']} h")
        for s, h in m["hours"].items():
            print(f"  {s:<17}{h:>7} h")


def cmd_qual(a):
    rec = qual.load(a.file, a.tool, a.pm, a.tech, a.verifier)
    for r in rec.results:
        print(f"  {'PASS' if r.passed else 'FAIL'}  {r.param} = {r.value} (spec {r.lo}-{r.hi})")
    decision, reasons = rec.decision()
    print(f"{rec.tool} {rec.pm_id}: {decision}")
    for r in reasons:
        print(f"  - {r}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="fabspc", description="Wafer fab SPC and test data toolkit")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("spc", help="control chart + Western Electric rules + OCAP")
    s.add_argument("file"); s.add_argument("--column", default="etch_rate_nm_min")
    s.add_argument("--baseline", type=int, default=0, help="set limits from the first N points")
    s.add_argument("--lsl", type=float); s.add_argument("--usl", type=float)
    s.set_defaults(fn=cmd_spc)

    s = sub.add_parser("ate", help="bin ATE results, yield, wafer map patterns")
    s.add_argument("results"); s.add_argument("limits"); s.add_argument("--map", action="store_true")
    s.set_defaults(fn=cmd_ate)

    s = sub.add_parser("e10", help="equipment state log metrics")
    s.add_argument("log"); s.set_defaults(fn=cmd_e10)

    s = sub.add_parser("qual", help="post-PM requalification gate")
    s.add_argument("file"); s.add_argument("--tool", default="ETCH-03"); s.add_argument("--pm", default="PM-2026-118")
    s.add_argument("--tech", default=""); s.add_argument("--verifier", default="")
    s.set_defaults(fn=cmd_qual)

    s = sub.add_parser("gen-data", help="regenerate the simulated data")
    s.add_argument("--out", default="data")
    s.set_defaults(fn=lambda a: print(f"wrote {simdata.write_all(a.out)}"))

    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
