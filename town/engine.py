"""TownEngine: advances the whole town one simulated minute at a time.

Sectors run in a fixed order, so each one can read what the ones before it
produced this minute. Decisions come after the simulation, so they see the
latest numbers and take effect on the following minute.
"""
from __future__ import annotations

import random
import threading
from typing import Any, Iterable

from shared.events import Event
from shared.llm import make_claude_caller
from town.base import Ctx, Sector
from town.sectors import build_sectors
from town.world import START_MINUTE, clock_label, hour_of_day


class TownEngine:
    def __init__(self, store: Any, claude_sectors: Iterable[str] = (),
                 seed: int | None = None, log_size: int = 60) -> None:
        self.store = store
        self.rng = random.Random(seed)
        self.sectors: dict[str, Sector] = {s.name: s for s in build_sectors()}
        wanted = set(claude_sectors)  # names of sectors, or "all"
        for sector in self.sectors.values():
            if sector.prompt and ("all" in wanted or sector.name in wanted):
                sector.caller = make_claude_caller(sector.prompt)
        self.minute = START_MINUTE
        self.log: list[str] = []
        self._log_size = log_size
        self._last_decided: dict[str, int | None] = {name: None for name in self.sectors}
        self._lock = threading.Lock()

    def step(self) -> None:
        with self._lock:
            self.minute += 1
            ctx = Ctx(self.minute, hour_of_day(self.minute), self.rng, self.sectors)
            for sector in self.sectors.values():
                sector.simulate(ctx)
            self._save_minute()
            for sector in self.sectors.values():
                last = self._last_decided[sector.name]
                due = last is None or self.minute - last >= sector.decide_every
                if sector.decide_every and due:
                    line = sector.decide(ctx)
                    self._last_decided[sector.name] = self.minute
                    if line:
                        self._log(line)

    def _save_minute(self) -> None:
        def m(sector: str, key: str) -> Any:
            return self.sectors[sector].metrics.get(key, 0)

        self.store.save_event(Event("town", "city", "minute", {
            "minute": self.minute,
            "load_kw": m("power", "load_kw"),
            "footfall": m("malls", "footfall"),
            "congestion": m("roads", "congestion"),
            "aqi": m("air", "aqi"),
        }))

    def _log(self, message: str) -> None:
        self.log.append(f"{clock_label(self.minute)} · {message}")
        del self.log[:-self._log_size]

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "clock": {"day": self.minute // 1440 + 1, "label": clock_label(self.minute),
                          "minute": self.minute},
                "sectors": [s.snapshot() for s in self.sectors.values()],
                "log": list(self.log),
            }