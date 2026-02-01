from __future__ import annotations

from dataclasses import dataclass

from ..value_objects.geo_point import GeoPoint
from ..value_objects.postal_code import PostalCode


@dataclass(frozen=True)
class ChargingStation:
    station_id: str
    operator: str
    display_name: str
    status: str
    street: str
    house_number: str
    postal_code: PostalCode
    city: str
    location: GeoPoint
    charging_points: int
    max_power_kw: float | None = None

    @property
    def is_operational(self) -> bool:
        return self.status.strip().lower() in {"in betrieb", "in betrieb "}
