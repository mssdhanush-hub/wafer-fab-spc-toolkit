from datetime import datetime

from fabspc import cli, e10, qual


def entry(state, start_h, end_h, tool="T1"):
    base = datetime(2026, 12, 1)
    from datetime import timedelta
    return {"tool": tool, "state": state, "note": "",
            "start": base + timedelta(hours=start_h), "end": base + timedelta(hours=end_h)}


def test_e10_metrics():
    log = [entry("PRODUCTIVE", 0, 10), entry("UNSCHEDULED_DOWN", 10, 12),
           entry("PRODUCTIVE", 12, 22), entry("UNSCHEDULED_DOWN", 22, 23),
           entry("NON_SCHEDULED", 23, 27)]
    m = e10.metrics(log, "T1")
    assert m["failures"] == 2
    assert m["mtbf_h"] == 10.0
    assert m["mttr_h"] == 1.5
    assert m["availability_pct"] == round(100 * 20 / 23, 1)


def test_e10_log_gaps_overlaps_and_bad_state():
    log = [entry("PRODUCTIVE", 0, 5), entry("STANDBY", 6, 8),
           entry("PRODUCTIVE", 7, 9), entry("COFFEE", 9, 10)]
    problems = e10.check_log(log)
    assert any("gap" in p for p in problems)
    assert any("overlap" in p for p in problems)
    assert any("unknown state" in p for p in problems)


def _rec(particles=12, tech="SM", verifier="JK"):
    return qual.QualRecord("ETCH-03", "PM-1", [qual.QualResult("particles", particles, 0, 20),
                                               qual.QualResult("uniformity", 2.0, 0, 3)], tech, verifier)


def test_qual_release_when_all_pass_and_signed():
    assert _rec().decision() == ("RELEASE", [])


def test_qual_hold_on_out_of_spec():
    decision, reasons = _rec(particles=34).decision()
    assert decision == "HOLD" and "particles" in reasons[0]


def test_qual_needs_second_person():
    assert _rec(verifier="").decision()[0] == "HOLD"
    decision, reasons = _rec(verifier="SM").decision()
    assert decision == "HOLD" and "different person" in reasons[0]


def test_cli_end_to_end_on_generated_data(tmp_path, capsys):
    d = tmp_path / "data"
    cli.main(["gen-data", "--out", str(d)])
    cli.main(["spc", str(d / "etch_rate_monitor.csv"), "--baseline", "20"])
    cli.main(["ate", str(d / "ate_results.csv"), str(d / "test_limits.csv")])
    cli.main(["e10", str(d / "e10_state_log.csv")])
    cli.main(["qual", str(d / "qual_fail.csv"), "--tech", "SM", "--verifier", "JK"])
    out = capsys.readouterr().out
    assert "Tool disposition: DOWN" in out
    assert "DATA ERROR" in out
    assert "PATTERN" in out
    assert "LOG PROBLEM" not in out
    assert "HOLD" in out
