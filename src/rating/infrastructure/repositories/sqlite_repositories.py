from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date, datetime

from ...domain.entities.rating import Rating
from ...domain.entities.station_rating_stats import StationRatingStats
from ...domain.entities.user_profile import UserProfile
from ...domain.ports.repositories import RatingsRepository, StationStatsRepository, UserProfileRepository


@dataclass
class SqliteRatingsRepository(RatingsRepository):
    con: sqlite3.Connection

    def add(self, rating: Rating) -> None:
        cur = self.con.cursor()
        cur.execute(
            """
            INSERT INTO ratings (rating_id, user_id, station_id, stars, review, created_at, charged_within_last_30_days, is_flagged)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                rating.rating_id,
                rating.user_id,
                rating.station_id,
                rating.stars,
                rating.review,
                rating.created_at.isoformat(),
                1 if rating.charged_within_last_30_days else 0,
                1 if rating.is_flagged else 0,
            ),
        )
        self.con.commit()

    def get_by_user_and_station(self, user_id: str, station_id: str) -> Rating | None:
        cur = self.con.cursor()
        row = cur.execute(
            "SELECT * FROM ratings WHERE user_id=? AND station_id=?", (user_id, station_id)
        ).fetchone()
        if row is None:
            return None
        return Rating(
            rating_id=row["rating_id"],
            user_id=row["user_id"],
            station_id=row["station_id"],
            stars=int(row["stars"]),
            review=row["review"],
            created_at=datetime.fromisoformat(row["created_at"]),
            charged_within_last_30_days=bool(row["charged_within_last_30_days"]),
            is_flagged=bool(row["is_flagged"]),
        )

    def count_user_ratings_on_date(self, user_id: str, day: date) -> int:
        cur = self.con.cursor()
        start = datetime.combine(day, datetime.min.time()).isoformat()
        end = datetime.combine(day, datetime.max.time()).isoformat()
        row = cur.execute(
            """
            SELECT COUNT(*) AS n FROM ratings
            WHERE user_id=? AND created_at BETWEEN ? AND ?
            """,
            (user_id, start, end),
        ).fetchone()
        return int(row["n"]) if row else 0

    def list_for_station(self, station_id: str, limit: int = 50) -> list[Rating]:
        cur = self.con.cursor()
        rows = cur.execute(
            """
            SELECT * FROM ratings WHERE station_id=?
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (station_id, limit),
        ).fetchall()
        out: list[Rating] = []
        for row in rows:
            out.append(
                Rating(
                    rating_id=row["rating_id"],
                    user_id=row["user_id"],
                    station_id=row["station_id"],
                    stars=int(row["stars"]),
                    review=row["review"],
                    created_at=datetime.fromisoformat(row["created_at"]),
                    charged_within_last_30_days=bool(row["charged_within_last_30_days"]),
                    is_flagged=bool(row["is_flagged"]),
                )
            )
        return out


@dataclass
class SqliteUserProfileRepository(UserProfileRepository):
    con: sqlite3.Connection

    def get_or_create(self, user_id: str) -> UserProfile:
        cur = self.con.cursor()
        row = cur.execute("SELECT * FROM user_profiles WHERE user_id=?", (user_id,)).fetchone()
        if row is None:
            profile = UserProfile(user_id=user_id, contribution_points=0, ratings_count=0)
            cur.execute(
                "INSERT INTO user_profiles (user_id, contribution_points, ratings_count) VALUES (?, ?, ?)",
                (profile.user_id, profile.contribution_points, profile.ratings_count),
            )
            self.con.commit()
            return profile
        return UserProfile(user_id=row["user_id"], contribution_points=int(row["contribution_points"]), ratings_count=int(row["ratings_count"]))

    def save(self, profile: UserProfile) -> None:
        cur = self.con.cursor()
        cur.execute(
            """
            INSERT INTO user_profiles (user_id, contribution_points, ratings_count)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET contribution_points=excluded.contribution_points, ratings_count=excluded.ratings_count
            """,
            (profile.user_id, profile.contribution_points, profile.ratings_count),
        )
        self.con.commit()


@dataclass
class SqliteStationStatsRepository(StationStatsRepository):
    con: sqlite3.Connection

    def get_or_create(self, station_id: str) -> StationRatingStats:
        cur = self.con.cursor()
        row = cur.execute("SELECT * FROM station_stats WHERE station_id=?", (station_id,)).fetchone()
        if row is None:
            stats = StationRatingStats(station_id=station_id, total_ratings=0, total_stars=0)
            cur.execute(
                "INSERT INTO station_stats (station_id, total_ratings, total_stars) VALUES (?, ?, ?)",
                (stats.station_id, stats.total_ratings, stats.total_stars),
            )
            self.con.commit()
            return stats
        return StationRatingStats(station_id=row["station_id"], total_ratings=int(row["total_ratings"]), total_stars=int(row["total_stars"]))

    def save(self, stats: StationRatingStats) -> None:
        cur = self.con.cursor()
        cur.execute(
            """
            INSERT INTO station_stats (station_id, total_ratings, total_stars)
            VALUES (?, ?, ?)
            ON CONFLICT(station_id) DO UPDATE SET total_ratings=excluded.total_ratings, total_stars=excluded.total_stars
            """,
            (stats.station_id, stats.total_ratings, stats.total_stars),
        )
        self.con.commit()

    def get_average_rating(self, station_id: str) -> float:
        cur = self.con.cursor()
        row = cur.execute("SELECT total_ratings, total_stars FROM station_stats WHERE station_id=?", (station_id,)).fetchone()
        if row is None:
            return 0.0
        total_ratings = int(row["total_ratings"])
        total_stars = int(row["total_stars"])
        if total_ratings <= 0:
            return 0.0
        return total_stars / total_ratings

    def list_all(self, *, min_ratings: int = 0) -> list[StationRatingStats]:
        cur = self.con.cursor()
        rows = cur.execute(
            """
            SELECT station_id, total_ratings, total_stars
            FROM station_stats
            WHERE total_ratings >= ?
            ORDER BY total_ratings DESC
            """,
            (min_ratings,),
        ).fetchall()
        return [
            StationRatingStats(
                station_id=r["station_id"],
                total_ratings=int(r["total_ratings"]),
                total_stars=int(r["total_stars"]),
            )
            for r in rows
        ]
