from backend.store import Store
from shared.events import Event


def test_save_event_is_counted_per_sector():
    store = Store(":memory:")
    store.save_event(Event("roads", "junction-1", "vehicle_count", {"vehicles_per_min": 12}))
    store.save_event(Event("roads", "junction-2", "vehicle_count", {"vehicles_per_min": 9}))

    assert store.count("roads") == 2
    assert store.count("power") == 0
