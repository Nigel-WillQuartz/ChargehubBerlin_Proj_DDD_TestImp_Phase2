from __future__ import annotations

from dataclasses import dataclass

from ..entities.user_profile import UserProfile


@dataclass(frozen=True)
class Badge:
    name: str
    description: str


class BadgeService:
    """Check achievements based on user stats."""

    def __init__(self, rating_expert_threshold: int = 10, community_champion_threshold: int = 100):
        self.rating_expert_threshold = rating_expert_threshold
        self.community_champion_threshold = community_champion_threshold

    def evaluate(self, profile: UserProfile) -> list[Badge]:
        badges: list[Badge] = []
        if profile.ratings_count >= self.rating_expert_threshold:
            badges.append(Badge("RatingExpert", f"Submitted {self.rating_expert_threshold}+ ratings"))
        if profile.contribution_points >= self.community_champion_threshold:
            badges.append(Badge("CommunityChampion", f"Earned {self.community_champion_threshold}+ contribution points"))
        return badges
