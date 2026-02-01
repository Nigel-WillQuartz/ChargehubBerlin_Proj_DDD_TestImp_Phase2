from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True)
class RatingValidationResult:
    ok: bool
    error: str | None = None


class RatingValidationService:
    def __init__(self, review_max_len: int = 500, one_star_min_len: int = 20):
        self.review_max_len = review_max_len
        self.one_star_min_len = one_star_min_len

    def validate_stars(self, stars: int) -> RatingValidationResult:
        if not isinstance(stars, int):
            return RatingValidationResult(False, "Stars must be an integer")
        if stars < 1 or stars > 5:
            return RatingValidationResult(False, "Stars must be between 1 and 5")
        return RatingValidationResult(True)

    def validate_review(self, stars: int, review: str | None) -> RatingValidationResult:
        txt = (review or "").strip()
        if len(txt) > self.review_max_len:
            return RatingValidationResult(False, f"Review must be at most {self.review_max_len} characters")
        if stars == 1 and len(txt) < self.one_star_min_len:
            return RatingValidationResult(False, f"1-star ratings require at least {self.one_star_min_len} characters of explanation")
        return RatingValidationResult(True)

    @staticmethod
    def is_within_last_30_days(charged: bool) -> RatingValidationResult:
        # We rely on user attestation in the UI (checkbox) because charging-session history is not available.
        if not charged:
            return RatingValidationResult(False, "You can only rate stations you have used within the last 30 days")
        return RatingValidationResult(True)

    @staticmethod
    def today(d: datetime | None = None) -> date:
        return (d or datetime.utcnow()).date()
