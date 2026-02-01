from __future__ import annotations

from dataclasses import dataclass

from ...domain.ports.repositories import ChargingStationRepositoryPort


@dataclass(frozen=True)
class NavigationOptionsDTO:
    distance_km: float
    walking_time_min: int
    driving_time_min: int


@dataclass(frozen=True)
class StationDetailDTO:
    station_id: str
    name: str
    operator: str
    address: str
    postal_code: str
    city: str
    charging_points: int
    status: str
    lat: float
    lon: float


class SelectStationUseCase:
    """UC1 helper: Load station details and provide simple navigation estimates."""

    def __init__(self, station_repo: ChargingStationRepositoryPort):
        self.station_repo = station_repo
        self._stations_cache: list | None = None

    def execute(
        self, station_id: str, distance_km: float | None = None
    ) -> tuple[StationDetailDTO, NavigationOptionsDTO | None]:
        if self._stations_cache is None:
            self._stations_cache = self.station_repo.load()

        station = next((s for s in self._stations_cache if s.station_id == station_id), None)
        if station is None:
            raise ValueError("Unknown station")

        detail = StationDetailDTO(
            station_id=station.station_id,
            name=station.display_name,
            operator=station.operator,
            address=f"{station.street} {station.house_number}",
            postal_code=station.postal_code.value,
            city=station.city,
            charging_points=station.charging_points,
            status=station.status,
            lat=station.location.lat,
            lon=station.location.lon,
        )

        if distance_km is None:
            return detail, None

        # Walking ~ 5 km/h, driving in city ~ 25 km/h (rough)
        walking_time = int(round((distance_km / 5.0) * 60))
        driving_time = int(round((distance_km / 25.0) * 60))
        nav = NavigationOptionsDTO(distance_km=distance_km, walking_time_min=walking_time, driving_time_min=driving_time)
        return detail, nav
