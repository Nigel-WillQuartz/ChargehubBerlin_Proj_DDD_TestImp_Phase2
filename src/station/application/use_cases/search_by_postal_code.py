from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from ...domain.events import PostalCodeSearchInitiated, SearchResultsCompiled
from ...domain.services.availability_service import AvailabilityService, AvailabilityStatus
from ...domain.value_objects.postal_code import PostalCode
from ...domain.ports.repositories import (
    ChargingStationRepositoryPort,
    PostalCodeGeoRepositoryPort,
    RatingSummaryPort,
)


@dataclass(frozen=True)
class StationSearchItemDTO:
    station_id: str
    name: str
    operator: str
    address: str
    postal_code: str
    city: str
    lat: float
    lon: float
    charging_points: int
    availability: AvailabilityStatus
    distance_km: float
    average_rating: float


@dataclass(frozen=True)
class StationSearchResultDTO:
    postal_code: str
    stations: list[StationSearchItemDTO]
    count_green: int
    count_red: int
    count_gray: int


class StationSearchByPostalCodeUseCase:
    """UC1: Search for charging stations within a radius of a Berlin postal code."""

    def __init__(
        self,
        station_repo: ChargingStationRepositoryPort,
        postal_geo_repo: PostalCodeGeoRepositoryPort,
        rating_summary: RatingSummaryPort,
        availability_service: AvailabilityService | None = None,
        radius_km: float = 5.0,
    ):
        self.station_repo = station_repo
        self.postal_geo_repo = postal_geo_repo
        self.rating_summary = rating_summary
        self.availability_service = availability_service or AvailabilityService()
        self.radius_km = radius_km

        self._stations_cache: list | None = None
        self._centroids_cache: dict[str, object] | None = None
        self._berlin_plz_set: set[str] | None = None

    def execute(self, postal_code_str: str, now: datetime | None = None) -> StationSearchResultDTO:
        now = now or datetime.utcnow()
        pc = PostalCode(postal_code_str)

        # Domain event (useful for logging)
        _ = PostalCodeSearchInitiated(occurred_at=now, postal_code=pc.value)

        if self._berlin_plz_set is None:
            self._berlin_plz_set = self.postal_geo_repo.load_postal_codes_set()
        if pc.value not in self._berlin_plz_set:
            raise ValueError("Postal code is not in Berlin")

        if self._centroids_cache is None:
            self._centroids_cache = self.postal_geo_repo.load_centroids()
        center = self._centroids_cache.get(pc.value)
        if center is None:
            raise ValueError("Unknown postal code")

        if self._stations_cache is None:
            self._stations_cache = self.station_repo.load()

        # Policy: stations within radius of the postal-code centroid.
        candidates = [s for s in self._stations_cache if s.postal_code.value in self._berlin_plz_set]

        items: list[StationSearchItemDTO] = []
        for s in candidates:
            dist = center.distance_km_to(s.location)
            if dist > self.radius_km:
                continue

            avail = self.availability_service.compute(s, now=now)
            avg_rating = self.rating_summary.get_average_rating(s.station_id)
            items.append(
                StationSearchItemDTO(
                    station_id=s.station_id,
                    name=s.display_name,
                    operator=s.operator,
                    address=f"{s.street} {s.house_number}",
                    postal_code=s.postal_code.value,
                    city=s.city,
                    lat=s.location.lat,
                    lon=s.location.lon,
                    charging_points=s.charging_points,
                    availability=avail,
                    distance_km=dist,
                    average_rating=avg_rating,
                )
            )

        # Sort policy: Availability, Distance, Rating
        def sort_key(i: StationSearchItemDTO):
            # Higher score first -> use negative
            return (-i.availability.score, i.distance_km, -i.average_rating)

        items.sort(key=sort_key)

        count_green = sum(1 for i in items if i.availability.category == "GREEN")
        count_red = sum(1 for i in items if i.availability.category == "RED")
        count_gray = sum(1 for i in items if i.availability.category == "GRAY")

        _ = SearchResultsCompiled(occurred_at=now, postal_code=pc.value, results_count=len(items))

        return StationSearchResultDTO(
            postal_code=pc.value,
            stations=items,
            count_green=count_green,
            count_red=count_red,
            count_gray=count_gray,
        )
