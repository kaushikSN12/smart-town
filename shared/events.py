"""Common event format every sector uses to report data to the town.

Any sector (roads, vehicles, power hub, malls...) sends the same shape,
so the backend and the City Manager never need sector-specific parsing.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any

REQUIRED_FIELDS = ("sector", "entity_id", "kind")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class Event:
    sector: str                      # e.g. "roads"
    entity_id: str                   # e.g. "junction-1"
    kind: str                        # e.g. "vehicle_count"
    payload: dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=_utc_now)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Event":
        missing = [name for name in REQUIRED_FIELDS if not data.get(name)]
        if missing:
            raise ValueError(f"event missing required fields: {missing}")
        return cls(
            sector=str(data["sector"]),
            entity_id=str(data["entity_id"]),
            kind=str(data["kind"]),
            payload=dict(data.get("payload") or {}),
            timestamp=data.get("timestamp") or _utc_now(),
        )
