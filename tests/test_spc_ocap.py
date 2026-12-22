import pytest

from fabspc import ocap, spc

STABLE = [250, 251, 249, 250, 252, 248, 250, 251, 249, 250, 251, 249]


def test_imr_limits_centre_and_sigma():
    lim = spc.imr_limits([10, 12, 10, 12])
    assert lim.centre == 11
    assert lim.sigma == pytest.approx(2 / 1.128)
    assert lim.ucl == pytest.approx(11 + 3 * 2 / 1.128)


def test_imr_needs_two_points():
    with pytest.raises(ValueError):
        spc.imr_limits([1.0])


def test_stable_process_has_no_violations():
    lim = spc.imr_limits(STABLE)
    assert spc.western_electric(STABLE, lim) == []
    assert ocap.disposition([]) == "OK"


def test_rule1_spike_puts_tool_down():
    lim = spc.imr_limits(STABLE)
    data = STABLE + [270]
    found = spc.western_electric(data, lim)
    assert any(v.rule == 1 and v.index == len(STABLE) for v in found)
    assert ocap.disposition(found) == "DOWN"
    assert ocap.actions(found)[0].startswith("Stop the tool")


def test_rule4_shift_of_eight_points():
    lim = spc.Limits(centre=250, ucl=259, lcl=241, sigma=3)
    data = [251] * 8
    found = spc.western_electric(data, lim)
    assert [v.rule for v in found] == [4]
    assert ocap.disposition(found) == "WATCH"


def test_rule2_two_of_three_beyond_two_sigma():
    lim = spc.Limits(centre=0, ucl=3, lcl=-3, sigma=1)
    found = spc.western_electric([0, 2.5, 0.1, 2.4], lim)
    assert any(v.rule == 2 and v.index == 3 for v in found)


def test_rule2_needs_same_side():
    lim = spc.Limits(centre=0, ucl=3, lcl=-3, sigma=1)
    found = spc.western_electric([2.5, -2.5, 0], lim)
    assert not any(v.rule == 2 for v in found)


def test_rule3_four_of_five_beyond_one_sigma():
    lim = spc.Limits(centre=0, ucl=3, lcl=-3, sigma=1)
    found = spc.western_electric([1.5, 1.2, 0.2, 1.4, 1.3], lim)
    assert any(v.rule == 3 and v.index == 4 for v in found)


def test_first_violations_one_per_rule():
    vs = [spc.Violation(9, 4, ""), spc.Violation(10, 4, ""), spc.Violation(3, 1, "")]
    assert [(v.rule, v.index) for v in spc.first_violations(vs)] == [(1, 3), (4, 9)]


def test_cpk():
    assert spc.cpk([9, 10, 11], 4, 16) == pytest.approx(2.0)


def test_actions_are_not_repeated():
    vs = [spc.Violation(1, 2, ""), spc.Violation(2, 3, "")]
    steps = ocap.actions(vs)
    assert len(steps) == len(set(steps))
