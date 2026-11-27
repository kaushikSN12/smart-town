import pytest

from sectors.roads.brain import (
    MAX_GREEN,
    MIN_GREEN,
    parse_claude_reply,
    plan_signal,
    rule_based_plan,
)
from sectors.roads.forecast import moving_average
from sectors.roads.simulator import JUNCTIONS, base_load


def test_rush_hour_is_busier_than_3am():
    assert base_load(9) > base_load(3)
    assert base_load(18) > base_load(3)


def test_junction_list_is_fixed():
    assert len(JUNCTIONS) == 4


def test_more_traffic_means_longer_green():
    low = rule_based_plan("junction-1", 5)
    high = rule_based_plan("junction-1", 55)
    assert low.green_seconds < high.green_seconds
    assert MIN_GREEN <= low.green_seconds
    assert high.green_seconds <= MAX_GREEN


def test_moving_average():
    assert moving_average([]) is None
    assert moving_average([10, 20, 30, 40], window=3) == 30.0


def test_valid_claude_reply_is_used():
    fake = lambda _: '{"green_seconds": 45, "reason": "Heavy queue from the north."}'
    plan = plan_signal("junction-1", 40, 38, claude=fake)
    assert plan.source == "claude"
    assert plan.green_seconds == 45


def test_code_fenced_reply_is_accepted():
    fenced = '```json\n{"green_seconds": 30, "reason": "Steady flow."}\n```'
    assert parse_claude_reply(fenced) == (30, "Steady flow.")


@pytest.mark.parametrize("bad_reply", [
    "not json at all",
    '{"green_seconds": 500, "reason": "too long"}',
    '{"reason": "missing the number"}',
    '{"green_seconds": 30, "reason": ""}',
])
def test_bad_reply_falls_back_to_rules(bad_reply):
    plan = plan_signal("junction-1", 40, None, claude=lambda _: bad_reply)
    assert plan.source == "rules"
    assert MIN_GREEN <= plan.green_seconds <= MAX_GREEN


def test_api_error_falls_back_to_rules_and_says_why():
    def broken(_):
        raise RuntimeError("network down")

    plan = plan_signal("junction-1", 40, None, claude=broken)
    assert plan.source == "rules"
    assert "Claude unavailable (RuntimeError)" in plan.reason
