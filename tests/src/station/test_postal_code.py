import pytest

from src.station.domain.value_objects.postal_code import PostalCode


def test_postal_code_accepts_5_digits():
    pc = PostalCode("10115")
    assert pc.value == "10115"
    assert pc.as_int() == 10115


def test_postal_code_rejects_non_digits():
    with pytest.raises(ValueError):
        PostalCode("10A15")


def test_postal_code_rejects_wrong_length():
    with pytest.raises(ValueError):
        PostalCode("1011")
