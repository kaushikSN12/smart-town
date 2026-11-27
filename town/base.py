"""Shared base for every sector.

A sector simulates its part of the town every minute. Every so often it makes a
decision: Claude if it's enabled and working, otherwise rules. Decisions
feed back into the town, so sectors affect each other.
"""
from __future__ import annotations

import json
import random
from dataclasses import dataclass
from typing import Any, Callable

from shared.llm import ClaudeCaller, strip_code_fences


@dataclass
class Ctx:
    minute: int
    hour: float
    rng: random.Random
    sectors: dict[str, "Sector"]

    def metric(self, sector: str, key: str, default: Any = 0) -> Any:
        return self.sectors[sector].metrics.get(key, default)

    def value(self, sector: str, key: str, default: Any = 0) -> Any:
        decision = self.sectors[sector].decision
        return decision["value"].get(key, default) if decision else default


class Sector:
    name = ""
    title = ""
    prompt = ""        # Claude system prompt; "" means rules only
    decide_every = 0  # sim minutes between decisions; 0 means never

    def __init__(self) -> None:
        self.metrics: dict[str, Any] = {}
        self.decision: dict[str, Any] | None = None
        self.caller: ClaudeCaller | None = None

    def simulate(self, ctx: Ctx) -> None:
        raise NotImplementedError

    def decide(self, ctx: Ctx) -> str | None:
        """Make a decision. Returns a line for the town log, or None."""
        return None

    def headline(self) -> str:
        return ""

    def snapshot(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "title": self.title,
            "headline": self.headline(),
            "metrics": self.metrics,
            "decision": self.decision,
        }


Validator = Callable[[dict], tuple[dict, str]]
Rules = Callable[[dict], tuple[dict, str]]


def decide_with(caller: ClaudeCaller | None, summary: dict,
                validate: Validator, rules: Rules) -> dict[str, Any]:
    """Ask Claude for JSON, check it, and fall back to rules on any problem.

    validate(data) returns (value, reason) or raises ValueError.
    rules(summary) returns (value, reason).
    """
    if caller is not None:
        try:
            data = json.loads(strip_code_fences(caller(json.dumps(summary))))
            value, reason = validate(data)
            return {"value": value, "source": "claude", "reason": reason}
        except Exception as exc:  # never let a bad answer stop the town
            value, reason = rules(summary)
            return {"value": value, "source": "rules",
                    "reason": f"Claude unavailable ({type(exc).__name__}); {reason}"}
    value, reason = rules(summary)
    return {"value": value, "source": "rules", "reason": reason}
