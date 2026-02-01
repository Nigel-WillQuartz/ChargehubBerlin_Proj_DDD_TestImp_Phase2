from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import pytest

from src.station.application.use_cases.search_by_postal_code import (
    StationSearchByPostalCodeUseCase,
)
from src.station.domain.entities.charging_station import ChargingStation
from src.station.domain.value_objects.geo_point import GeoPoint
from src.station.domain.value_objects.postal_code import PostalCode


@dataclass
class _StationRepo:
    stations: list

    def load(self):
        return self.stations


@dataclass
class _GeoRepo:
    plz_set: set[str]
    centroids: dict[str, GeoPoint]

    def load_postal_codes_set(self):
        return self.plz_set

    def load_centroids(self):
        return self.centroids


@dataclass
class _RatingSummary:
    avgs: dict[str, float]

    def get_average_rating(self, station_id: str) -> float:
        return float(self.avgs.get(station_id, 0.0))


def test_search_validates_berlin_postal_code():
    stations = []
    uc = StationSearchByPostalCodeUseCase(
        station_repo=_StationRepo(stations),
        postal_geo_repo=_GeoRepo(plz_set={"10115"}, centroids={"10115": GeoPoint(52.5, 13.4)}),
        rating_summary=_RatingSummary(avgs={}),
    )
    with pytest.raises(ValueError):
        uc.execute("99999")


def test_sorting_availability_then_distance_then_rating():
    s1 = ChargingStation(
        station_id="s1",
        operator="op",
        display_name="A",
        status="In Betrieb",
        street="x",
        house_number="1",
        postal_code=PostalCode("10115"),
        city="Berlin",
        location=GeoPoint(52.500, 13.400),
        charging_points=8,
    )
    s2 = ChargingStation(
        station_id="s2",
        operator="op",
        display_name="B",
        status="In Betrieb",
        street="x",
        house_number="2",
        postal_code=PostalCode("10115"),
        city="Berlin",
        location=GeoPoint(52.501, 13.401),
        charging_points=1,
    )

    # Pretend s2 has higher rating, but availability should dominate
    rating_summary = _RatingSummary(avgs={"s1": 4.0, "s2": 5.0})

    uc = StationSearchByPostalCodeUseCase(
        station_repo=_StationRepo([s1, s2]),
        postal_geo_repo=_GeoRepo(plz_set={"10115"}, centroids={"10115": GeoPoint(52.5, 13.4)}),
        rating_summary=rating_summary,
    )

    res = uc.execute("10115", now=datetime(2026, 1, 1, 12, 0))
    assert [x.station_id for x in res.stations] == ["s1", "s2"]
