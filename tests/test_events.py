import pytest

from shared.events import Event


def test_event_round_trip_keeps_all_fields():
    event = Event(sector="roads", entity_id="junction-1",
                  kind="vehicle_count", payload={"vehicles_per_min": 12})
    assert Event.from_dict(event.to_dict()) == event


def test_missing_required_field_is_rejected():
    with pytest.raises(ValueError, match="entity_id"):
        Event.from_dict({"sector": "roads", "kind": "vehicle_count"})
