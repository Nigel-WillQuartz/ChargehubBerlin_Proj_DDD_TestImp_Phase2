from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PostalCode:
    """German postal code used for searching.

    We treat it as a 5-digit string because leading zeros would be meaningful
    in other contexts (Berlin PLZ doesn't start with 0, but keep it general).
    """

    value: str

    def __post_init__(self) -> None:
        v = self.value.strip()
        if len(v) != 5 or not v.isdigit():
            raise ValueError("Postal code must be exactly 5 digits")
        object.__setattr__(self, "value", v)

    def as_int(self) -> int:
        return int(self.value)
