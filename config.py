from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AppConfig:
    """Central configuration for the Streamlit app.

    Kept at repo root to mirror the structure used by similar Streamlit projects.
    """

    stations_csv: str = "Ladesaeulenregister.csv"
    postal_centroids_csv: str = "geodata_berlin_plz.csv"

    # UC1
    search_radius_km: float = 5.0

    # UC2
    daily_rating_limit: int = 5


DEFAULT_CONFIG = AppConfig()
