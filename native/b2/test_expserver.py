"""The start conditions of the experimental-server launcher (no Docker needed)."""
from native.b2.expserver import refusal


def test_refuses_names_outside_the_experiments():
    assert "not an experiment name" in refusal("wm-typedb", 2.5, [], True)


def test_refuses_limits_below_the_minimum():
    assert "below the 1.5 GiB minimum" in refusal("wm-b2-dev", 1.0, [], True)


def test_one_experiment_server_at_a_time():
    assert "one at a time" in refusal("wm-b2-dev", 1.5, ["wm-b2-mem"], True)
    assert refusal("wm-b2-dev", 1.5, ["wm-b2-mem"], True, second="reason") is None
    assert refusal("wm-b2-mem", 2.5, ["wm-b2-mem"], True) is None


def test_refuses_when_the_budget_check_fails():
    assert "budget" in refusal("wm-b2-dev", 1.5, [], False)


def test_starts_when_every_condition_holds():
    assert refusal("wm-b2-mem", 2.5, [], True) is None
