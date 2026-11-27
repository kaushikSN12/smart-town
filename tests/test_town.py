import random

import pytest

from backend.store import Store
from town.base import Ctx
from town.engine import TownEngine
from town.sectors.malls import Mall
from town.sectors.power import Power
from town.world import START_MINUTE, clock_label

EVENING = 19 * 60 + 30  # 19:30, the mall's busiest time


def engine() -> TownEngine:
    return TownEngine(Store(":memory:"), seed=1)


def run_until(eng: TownEngine, minute: int) -> None:
    while eng.minute < minute:
        eng.step()


def test_clock_starts_at_0600_on_day_1():
    assert clock_label(engine().minute) == "Day 1, 06:00"


def test_all_seventeen_sectors_are_built():
    assert len(engine().sectors) == 17


def test_one_step_saves_a_reading_and_logs_decisions():
    store = Store(":memory:")
    eng = TownEngine(store, seed=1)
    eng.step()
    assert eng.minute == START_MINUTE + 1
    assert store.count("town") == 1
    assert eng.log  # every sector with a decision makes one on the first minute


def test_evening_brings_mall_visitors():
    eng = engine()
    run_until(eng, EVENING)
    assert eng.sectors["malls"].metrics["footfall"] > 400


def test_evening_load_forces_power_to_dim():
    eng = engine()
    run_until(eng, EVENING + 30)
    assert eng.sectors["power"].metrics["status"] in ("overloaded", "dimming")


def test_dimming_cuts_mall_footfall():
    def footfall(shed: int) -> int:
        power = Power()
        power.decision = {"value": {"shed_percent": shed}, "source": "rules", "reason": ""}
        mall = Mall()
        mall.simulate(Ctx(EVENING, 19.5, random.Random(7), {"power": power}))
        return mall.metrics["footfall"]

    assert footfall(60) < footfall(0)


def test_claude_is_not_asked_when_load_is_within_capacity():
    def spy(_prompt: str) -> str:
        raise AssertionError("Claude should not be called")

    power = Power()
    power.metrics = {"raw_load_kw": 400, "dimmable_raw_kw": 150}
    power.caller = spy
    power.decide(Ctx(12 * 60, 12.0, random.Random(1), {"power": power}))
    assert power.decision["value"]["shed_percent"] == 0


def test_valid_claude_reply_is_used_when_over_capacity():
    power = Power()
    power.metrics = {"raw_load_kw": 800, "dimmable_raw_kw": 200}
    power.caller = lambda _prompt: '{"shed_percent": 30, "reason": "Evening peak."}'
    power.decide(Ctx(EVENING, 19.5, random.Random(1), {"power": power}))
    assert power.decision["source"] == "claude"
    assert power.decision["value"]["shed_percent"] == 30


@pytest.mark.parametrize("bad_reply", [
    "not json at all",
    '{"shed_percent": 90, "reason": "too much"}',
    '{"shed_percent": 10, "reason": ""}',
])
def test_bad_claude_reply_falls_back_to_rules(bad_reply):
    power = Power()
    power.metrics = {"raw_load_kw": 800, "dimmable_raw_kw": 200}
    power.caller = lambda _prompt: bad_reply
    power.decide(Ctx(EVENING, 19.5, random.Random(1), {"power": power}))
    assert power.decision["source"] == "rules"
    assert 0 < power.decision["value"]["shed_percent"] <= 60
