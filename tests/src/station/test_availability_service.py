from datetime import datetime

from src.station.domain.services.availability_service import AvailabilityService
from src.station.domain.entities.charging_station import ChargingStation
from src.station.domain.value_objects.geo_point import GeoPoint
from src.station.domain.value_objects.postal_code import PostalCode


def _station(status: str, points: int) -> ChargingStation:
    return ChargingStation(
        station_id="s1",
        operator="op",
        display_name="name",
        status=status,
        street="street",
        house_number="1",
        postal_code=PostalCode("10115"),
        city="Berlin",
        location=GeoPoint(52.5, 13.4),
        charging_points=points,
    )


def test_non_operational_is_gray():
    svc = AvailabilityService()
    s = _station("Außer Betrieb", 4)
    a = svc.compute(s, now=datetime(2026, 1, 1, 12, 0))
    assert a.category == "GRAY"


def test_operational_high_capacity_is_green():
    svc = AvailabilityService()
    s = _station("In Betrieb", 8)
    a = svc.compute(s, now=datetime(2026, 1, 1, 12, 0))
    assert a.category == "GREEN"


def test_peak_hours_reduce_score():
    svc = AvailabilityService()
    s = _station("In Betrieb", 8)
    offpeak = svc.compute(s, now=datetime(2026, 1, 1, 12, 0)).score
    peak = svc.compute(s, now=datetime(2026, 1, 1, 8, 0)).score
    assert peak < offpeak
