from __future__ import annotations

import pandas as pd

from src.station.infrastructure.repositories.charging_station_repository import (
    ChargingStationRepository,
    _stable_station_id,
)
from src.station.infrastructure.repositories.postal_code_geo_repository import (
    PostalCodeGeoRepository,
)


def test_charging_station_repository_parses_minimal_csv(tmp_path):
    df = pd.DataFrame(
        [
            {
                "Betreiber": "Operator",
                "Straße": "Main",
                "Hausnummer": "1",
                "Postleitzahl": "10115",
                "Ort": "Berlin",
                "Breitengrad": "52,5",
                "Längengrad": "13,4",
                "Anzahl Ladepunkte": "2",
            }
        ]
    )

    csv_path = tmp_path / "stations.csv"
    df.to_csv(csv_path, sep=";", index=False, encoding="utf-8-sig")

    repo = ChargingStationRepository(csv_path=csv_path)
    stations = repo.load()

    assert len(stations) == 1
    s = stations[0]
    assert s.postal_code.value == "10115"
    assert s.city == "Berlin"
    assert s.charging_points == 2
    assert s.location.lat == 52.5
    assert s.location.lon == 13.4

    # Stable station id is deterministic
    sid1 = _stable_station_id("Operator", "Main", "1", "10115", "52.5", "13.4")
    sid2 = _stable_station_id("Operator", "Main", "1", "10115", "52.5", "13.4")
    assert sid1 == sid2


def test_postal_code_geo_repository_loads_centroids_and_plz_set(tmp_path):
    df = pd.DataFrame(
        [
            {
                "PLZ": 10115,
                "geometry": "POLYGON ((0 0, 2 0, 2 2, 0 2, 0 0))",
            }
        ]
    )
    csv_path = tmp_path / "plz.csv"
    df.to_csv(csv_path, sep=";", index=False, encoding="utf-8")

    repo = PostalCodeGeoRepository(geodata_csv_path=csv_path)

    plz_set = repo.load_postal_codes_set()
    assert "10115" in plz_set

    centroids = repo.load_centroids()
    c = centroids["10115"]
    # polygon centroid of a 2x2 square => (1,1)
    assert c.lat == 1.0
    assert c.lon == 1.0
