"""All town sectors, in the order they run each minute.

Order matters: a sector can read anything earlier in this list from the same
minute, and anything later from the minute before.
"""
from __future__ import annotations

from town.base import Sector
from town.sectors.homes import Homes
from town.sectors.malls import Mall
from town.sectors.cafes import Cafes
from town.sectors.cinema import Cinema
from town.sectors.shops import Shops
from town.sectors.streetlights import Streetlights
from town.sectors.roads import Roads
from town.sectors.vehicles import Vehicles
from town.sectors.transport import Transport
from town.sectors.parking import Parking
from town.sectors.water import Water
from town.sectors.waste import Waste
from town.sectors.air import Air
from town.sectors.emergency import Emergency
from town.sectors.citizens import Citizens
from town.sectors.power import Power
from town.sectors.city_manager import CityManager


def build_sectors() -> list[Sector]:
    return [
        Homes(), Mall(), Cafes(), Cinema(), Shops(), Streetlights(),
        Roads(), Vehicles(), Transport(), Parking(), Water(), Waste(),
        Air(), Emergency(), Citizens(), Power(), CityManager(),
    ]
