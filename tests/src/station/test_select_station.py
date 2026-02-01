from __future__ import annotations

from dataclasses import dataclass

import pytest

from src.station.application.use_cases.select_station import SelectStationUseCase
from src.station.domain.entities.charging_station import ChargingStation
from src.station.domain.value_objects.geo_point import GeoPoint
from src.station.domain.value_objects.postal_code import PostalCode


@dataclass
class _StationRepo:
    stations: list[ChargingStation]
    calls: int = 0

    def load(self):
        self.calls += 1
        return self.stations


def _mk_station(station_id: str) -> ChargingStation:
    return ChargingStation(
        station_id=station_id,
        operator="op",
        display_name="Main 1, 10115 Berlin",
        status="In Betrieb",
        street="Main",
        house_number="1",
        postal_code=PostalCode("10115"),
        city="Berlin",
        location=GeoPoint(52.5, 13.4),
        charging_points=4,
    )


def test_select_station_returns_details_and_navigation_times():
    repo = _StationRepo(stations=[_mk_station("s1")])
    uc = SelectStationUseCase(repo)

    detail, nav = uc.execute("s1", distance_km=2.5)

    assert detail.station_id == "s1"
    assert detail.city == "Berlin"
    assert detail.postal_code == "10115"
    assert detail.lat == pytest.approx(52.5)
    assert detail.lon == pytest.approx(13.4)

    assert nav is not None
    assert nav.distance_km == pytest.approx(2.5)
    # Walking ~ 5 km/h => 2.5km => 30min
    assert nav.walking_time_min == 30
    # Driving ~ 25 km/h => 2.5km => 6min
    assert nav.driving_time_min == 6


def test_select_station_uses_cache_and_raises_for_unknown_station():
    repo = _StationRepo(stations=[_mk_station("s1")])
    uc = SelectStationUseCase(repo)

    uc.execute("s1")
    uc.execute("s1")
    assert repo.calls == 1  # cached

    with pytest.raises(ValueError):
        uc.execute("unknown")
