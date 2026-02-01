from __future__ import annotations

from abc import ABC, abstractmethod

from ..entities.charging_station import ChargingStation
from ..value_objects.geo_point import GeoPoint


class ChargingStationRepositoryPort(ABC):
    @abstractmethod
    def load(self) -> list[ChargingStation]:
        ...


class PostalCodeGeoRepositoryPort(ABC):
    @abstractmethod
    def load_centroids(self) -> dict[str, GeoPoint]:
        ...

    @abstractmethod
    def load_postal_codes_set(self) -> set[str]:
        ...


class RatingSummaryPort(ABC):
    """Anti-corruption port to access rating summaries from the Rating context."""

    @abstractmethod
    def get_average_rating(self, station_id: str) -> float:
        ...
