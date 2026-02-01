from __future__ import annotations

import re


class ProfanityFilter:
    """Very small, explainable profanity filter.

    This is intentionally minimal (no external dependency) so it is
    deterministic and easy to unit test.
    """

    def __init__(self, banned_words: list[str] | None = None):
        banned_words = banned_words or [
            # English
            "fuck", "shit", "bitch", "asshole",
            # German
            "scheiße", "scheisse", "fick", "arschloch",
        ]
        # compile as word boundaries where possible
        self._patterns = [re.compile(rf"\b{re.escape(w)}\b", re.IGNORECASE) for w in banned_words]

    def contains_profanity(self, text: str | None) -> bool:
        if not text:
            return False
        return any(p.search(text) is not None for p in self._patterns)
