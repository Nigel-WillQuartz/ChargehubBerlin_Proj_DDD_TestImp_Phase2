from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from ...domain.value_objects.geo_point import GeoPoint


def _parse_polygon_wkt(wkt: str) -> list[tuple[float, float]]:
    """Parse a simple WKT POLYGON into a list of (x, y) coordinate tuples.

    Expected format: POLYGON ((x y, x y, ...))

    We implement a small parser to avoid requiring heavy geometry dependencies.
    """
    s = (wkt or "").strip()
    if not s.upper().startswith("POLYGON"):
        raise ValueError("Unsupported geometry type")

    # Extract the first ring
    start = s.find("((")
    end = s.find("))", start + 2)
    if start == -1 or end == -1:
        raise ValueError("Invalid WKT polygon")

    ring = s[start + 2 : end]
    points: list[tuple[float, float]] = []
    for part in ring.split(","):
        part = part.strip()
        if not part:
            continue
        xy = part.split()
        if len(xy) < 2:
            continue
        x = float(xy[0])
        y = float(xy[1])
        points.append((x, y))

    if len(points) < 3:
        raise ValueError("Polygon has too few points")

    return points


def _polygon_centroid(points: list[tuple[float, float]]) -> tuple[float, float]:
    """Compute polygon centroid for a closed ring using the area-weighted formula.

    Returns (cx, cy) in the same coordinate system as the input points.
    """
    # Ensure closed
    if points[0] != points[-1]:
        pts = points + [points[0]]
    else:
        pts = points

    a2 = 0.0  # 2*area
    cx6a = 0.0
    cy6a = 0.0
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        cross = x0 * y1 - x1 * y0
        a2 += cross
        cx6a += (x0 + x1) * cross
        cy6a += (y0 + y1) * cross

    if abs(a2) < 1e-12:
        # Degenerate polygon -> fallback to mean
        xs = [x for x, _ in points]
        ys = [y for _, y in points]
        return (sum(xs) / len(xs), sum(ys) / len(ys))

    area = a2 / 2.0
    cx = cx6a / (6.0 * area)
    cy = cy6a / (6.0 * area)
    return cx, cy


@dataclass
class PostalCodeGeoRepository:
    geodata_csv_path: Path

    def load_centroids(self) -> dict[str, GeoPoint]:
        df = pd.read_csv(self.geodata_csv_path, sep=";")
        centroids: dict[str, GeoPoint] = {}
        for _, r in df.iterrows():
            plz = str(int(r["PLZ"])).zfill(5)
            pts = _parse_polygon_wkt(str(r["geometry"]))
            cx, cy = _polygon_centroid(pts)
            centroids[plz] = GeoPoint(lat=float(cy), lon=float(cx))
        return centroids

    def load_postal_codes_set(self) -> set[str]:
        df = pd.read_csv(self.geodata_csv_path, sep=";")
        return {str(int(v)).zfill(5) for v in df["PLZ"].tolist()}
