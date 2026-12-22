# Wafer Fab SPC & Test Data Toolkit

A Python toolkit for the shift-to-shift data work of a wafer fab manufacturing
technician: charting tool monitors, acting on out-of-control points, reading
automated test equipment (ATE) results, spotting wafer-map defect patterns,
logging equipment state and releasing a tool after preventive maintenance.

I built it to learn how fab production data is used to keep tools in control
and to reduce defects. It follows on from my
[Fab Equipment Maintenance Toolkit](https://github.com/mssdhanush-hub/fab-equipment-maintenance-toolkit)
(vacuum, pneumatics, PM and OEE).

> **All data is simulated** (`python -m fabspc gen-data`, fixed seed). This is a
> learning project. It is not connected to real equipment or a real MES.

## What it does

| Command | What it covers on the floor |
|---|---|
| `spc` | **Tool monitor SPC.** I-MR control limits from a baseline, Cpk against spec, the four **Western Electric rules**, then the **OCAP** (out-of-control action plan): what to do, in order, and whether the tool stays up (`OK` / `WATCH` / `DOWN`). |
| `ate` | **ATE results.** Checks every die's parametric tests (VTH, IDSAT, leakage) against limits, assigns a bin (first failing test wins, missing test = bin 99), reports yield and a bin Pareto. **Bad data entries** (non-numbers, duplicates, unknown tests) are reported, not silently dropped. |
| `ate --map` | **Wafer map and defect patterns.** Text wafer map; edge-vs-centre yield (edge ring, clamp, uniformity) and connected fail clusters (particles, scratches, wafer handling). |
| `e10` | **Equipment state log (SEMI E10 states).** Flags gaps, overlaps and unknown states in the log; hours per state, availability, MTBF and MTTR. |
| `qual` | **Post-PM requalification gate.** Particle adders, etch rate, uniformity and base pressure against spec. The tool is released only if all pass **and** a second, different person verifies the record. |

## Quick start

```bash
python -m fabspc gen-data                                           # simulated data into data/
python -m fabspc spc data/etch_rate_monitor.csv --baseline 20 --lsl 235 --usl 265
python -m fabspc ate data/ate_results.csv data/test_limits.csv --map
python -m fabspc e10 data/e10_state_log.csv
python -m fabspc qual data/qual_fail.csv --tech SM --verifier JK
python -m pytest -q                                                 # 27 tests
```

Python 3.10+ only, no packages needed (pytest for the tests).

## Example output (simulated wafer W02)

```
W02: 115/149 good, yield 77.2%, fail bins [(4, 14), (3, 13), (2, 7)]
  PATTERN EDGE: edge yield 58.3% vs centre 89.9% -> check edge ring / clamp, chuck temperature and film uniformity
  PATTERN CLUSTER: 9 connected failing dies -> check for particles, scratches and wafer handling (robot end effector)
```

```
ETCH-03 PM-2026-118: HOLD
  - particle_adders = 34.0 outside 0.0-20.0
  - verifier must be a different person from the technician
```

## Modules

| File | Content |
|---|---|
| `fabspc/spc.py` | I-MR limits, Western Electric rules, Cpk |
| `fabspc/ocap.py` | Rule → actions and tool disposition |
| `fabspc/ate.py` | Test limits, binning, data-entry checks, yield summary |
| `fabspc/wafermap.py` | Wafer map, zone yield, cluster finding |
| `fabspc/e10.py` | Equipment state log checks and metrics |
| `fabspc/qual.py` | Post-PM qualification gate with second-person verification |
| `fabspc/simdata.py` | Simulated data generator |

## What I would add next

- p-charts for defect counts per wafer from an inspection tool
- Reading a real STDF test file instead of CSV
- Hands-on: run monitor wafers and quals on a real tool under supervision
