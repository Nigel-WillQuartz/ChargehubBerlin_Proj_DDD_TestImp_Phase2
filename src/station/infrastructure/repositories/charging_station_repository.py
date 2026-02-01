from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from ...domain.entities.charging_station import ChargingStation
from ...domain.value_objects.geo_point import GeoPoint
from ...domain.value_objects.postal_code import PostalCode


def _stable_station_id(operator: str, street: str, house_number: str, postal_code: str, lat: str, lon: str) -> str:
    raw = "|".join([(operator or "").strip(), (street or "").strip(), (house_number or "").strip(), (postal_code or "").strip(), (lat or "").strip(), (lon or "").strip()])
    return hashlib.sha1(raw.encode("utf-8", errors="ignore")).hexdigest()[:16]


@dataclass
class ChargingStationRepository:
    csv_path: Path

    def load(self) -> list[ChargingStation]:
        try:
            df = pd.read_csv(self.csv_path, sep=";", encoding="utf-8-sig", dtype=str)
        except UnicodeDecodeError:
            df = pd.read_csv(self.csv_path, sep=';', encoding='latin1', dtype=str)

        # Fix header if metadata rows exist (Bundesnetzagentur register)
        if "Postleitzahl" not in df.columns:
            mask = df.apply(lambda row: row.astype(str).str.contains("Postleitzahl").any(), axis=1)
            if not mask.any():
                raise KeyError("Could not find header row containing 'Postleitzahl' in charging station register")
            header_idx = mask[mask].index[0]
            new_header = df.loc[header_idx]
            df = df.loc[header_idx + 1 :].reset_index(drop=True)
            df.columns = new_header

        # Normalize longitude column
        lon_col = "Längengrad" if "Längengrad" in df.columns else ("Langengrad" if "Langengrad" in df.columns else None)
        if lon_col is None:
            raise KeyError("Neither 'Längengrad' nor 'Langengrad' found")

        required = [
            "Betreiber",
            "Straße",
            "Hausnummer",
            "Postleitzahl",
            "Ort",
            "Breitengrad",
            lon_col,
            "Anzahl Ladepunkte",
        ]
        missing = [c for c in required if c not in df.columns]
        if missing:
            raise KeyError(f"Missing required columns: {missing}")

        df2 = df[required].copy()

        # Convert numeric fields
        df2["Postleitzahl"] = pd.to_numeric(df2["Postleitzahl"], errors="coerce")
        df2 = df2.dropna(subset=["Postleitzahl", "Breitengrad", lon_col])
        df2["Postleitzahl"] = df2["Postleitzahl"].astype(int).astype(str)

        df2["Breitengrad"] = df2["Breitengrad"].astype(str).str.replace(",", ".", regex=False)
        df2[lon_col] = df2[lon_col].astype(str).str.replace(",", ".", regex=False)

        df2["lat"] = pd.to_numeric(df2["Breitengrad"], errors="coerce")
        df2["lon"] = pd.to_numeric(df2[lon_col], errors="coerce")
        df2["points"] = pd.to_numeric(df2["Anzahl Ladepunkte"], errors="coerce").fillna(0).astype(int)
        df2 = df2.dropna(subset=["lat", "lon"])

        stations: list[ChargingStation] = []
        for _, r in df2.iterrows():
            plz = str(r["Postleitzahl"]).strip()
            try:
                pc = PostalCode(plz)
            except ValueError:
                continue

            operator = str(r["Betreiber"] or "").strip()
            street = str(r["Straße"] or "").strip()
            house_number = str(r["Hausnummer"] or "").strip()
            station_id = _stable_station_id(operator, street, house_number, plz, str(r["lat"]), str(r["lon"]))

            stations.append(
                ChargingStation(
                    station_id=station_id,
                    operator=operator,
                    display_name=f"{street} {house_number}, {pc} {str(r['Ort'] or '').strip()}".strip(" ,") or operator,
                    status="ACTIVE",
                    street=street,
                    house_number=house_number,
                    postal_code=pc,
                    city=str(r["Ort"] or "").strip(),
                    location=GeoPoint(float(r["lat"]), float(r["lon"])),
                    charging_points=int(r["points"]),
                )
            )

        return stations