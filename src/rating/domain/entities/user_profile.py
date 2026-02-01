from __future__ import annotations

from dataclasses import dataclass


@dataclass
class UserProfile:
    user_id: str
    contribution_points: int = 0
    ratings_count: int = 0
