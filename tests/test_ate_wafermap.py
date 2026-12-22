import csv

from fabspc import ate, wafermap

LIMITS = {
    "VTH_V": ate.TestLimit("VTH_V", 0.4, 0.6, 2),
    "ILEAK_NA": ate.TestLimit("ILEAK_NA", 0, 10, 4),
}


def write_csv(path, header, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    return path


def test_bin_pass():
    d = ate.bin_die(ate.Die("W1", 0, 0, values={"VTH_V": 0.5, "ILEAK_NA": 1}), LIMITS)
    assert d.passed and d.bin == 1


def test_first_failing_test_sets_bin():
    d = ate.bin_die(ate.Die("W1", 0, 0, values={"VTH_V": 0.7, "ILEAK_NA": 50}), LIMITS)
    assert d.bin == 2 and d.failed_test == "VTH_V"


def test_limit_edges_are_inside_spec():
    d = ate.bin_die(ate.Die("W1", 0, 0, values={"VTH_V": 0.6, "ILEAK_NA": 0}), LIMITS)
    assert d.passed


def test_missing_test_is_incomplete():
    d = ate.bin_die(ate.Die("W1", 0, 0, values={"VTH_V": 0.5}), LIMITS)
    assert d.bin == ate.INCOMPLETE_BIN


def test_read_results_reports_bad_data(tmp_path):
    p = write_csv(tmp_path / "r.csv", ["wafer_id", "x", "y", "test", "value"], [
        ["W1", 0, 0, "VTH_V", 0.5], ["W1", 0, 0, "ILEAK_NA", 1],
        ["W1", 0, 0, "VTH_V", 0.51],          # duplicate
        ["W1", 1, 0, "VTH_V", "n/a"],         # not a number
        ["W1", 1, 0, "BOGUS", 1],             # unknown test
    ])
    dies, errors = ate.read_results(p, LIMITS)
    assert len(errors) == 3
    assert any("duplicate" in e for e in errors)
    assert any("not a number" in e for e in errors)
    assert any("unknown test" in e for e in errors)
    assert len(dies) == 1 and dies[0].passed


def test_summary_yield_and_pareto():
    dies = [ate.Die("W1", i, 0, bin=b) for i, b in enumerate([1, 1, 1, 2, 2, 4])]
    s = ate.summary(dies)["W1"]
    assert s["yield_pct"] == 50.0
    assert s["bin_pareto"][0] == (2, 2)


def _wafer(fail):
    return [ate.Die("W", x, y, bin=2 if fail(x, y) else 1)
            for x in range(-5, 6) for y in range(-5, 6) if x * x + y * y <= 25]


def test_edge_pattern_detected():
    dies = _wafer(lambda x, y: x * x + y * y > 14)
    names = [p[0] for p in wafermap.patterns(dies)]
    assert "EDGE" in names


def test_cluster_pattern_detected():
    dies = _wafer(lambda x, y: 0 <= x <= 2 and 0 <= y <= 1)
    assert wafermap.largest_fail_cluster(dies) == 6
    assert [p[0] for p in wafermap.patterns(dies)] == ["CLUSTER"]


def test_scattered_fails_are_not_a_cluster():
    dies = _wafer(lambda x, y: (x, y) in {(0, 0), (2, 2), (-2, 3)})
    assert wafermap.largest_fail_cluster(dies) == 1
    assert wafermap.patterns(dies) == []


def test_render_marks_fail_bins():
    dies = [ate.Die("W", 0, 0, bin=1), ate.Die("W", 1, 0, bin=3)]
    assert wafermap.render(dies) == ".3"
