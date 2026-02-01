from src.rating.domain.services.rating_validation_service import RatingValidationService


def test_stars_range():
    svc = RatingValidationService()
    assert svc.validate_stars(1).ok
    assert svc.validate_stars(5).ok
    assert not svc.validate_stars(0).ok
    assert not svc.validate_stars(6).ok


def test_one_star_requires_explanation():
    svc = RatingValidationService(one_star_min_len=10)
    assert not svc.validate_review(1, "too short").ok
    assert svc.validate_review(1, "long enough text").ok


def test_review_max_len():
    svc = RatingValidationService(review_max_len=5)
    assert not svc.validate_review(3, "123456").ok
    assert svc.validate_review(3, "12345").ok
