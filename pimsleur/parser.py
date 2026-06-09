"""Parse Quizlet-style tab-separated flashcard text into :class:`Card` objects.

Expected format is one card per line with a single TAB between the two sides::

    Ayer hablé con mi madre.<TAB>Yesterday I talked with my mother.

Blank lines, ``#`` comments, and malformed lines (no tab, or an empty side) are
skipped so that a messy copy-paste from Quizlet still works.
"""

from __future__ import annotations

from typing import List

from .models import Card

SPANISH_FIRST = "spanish-first"
ENGLISH_FIRST = "english-first"


def parse_cards(text: str, order: str = SPANISH_FIRST) -> List[Card]:
    """Turn raw flashcard text into a list of :class:`Card`.

    Args:
        text: The full contents of the flashcard file.
        order: ``"spanish-first"`` (default) if the Spanish side comes before the
            tab, or ``"english-first"`` if the English side comes first.

    Returns:
        Parsed cards in the order they appear in the file.
    """
    if order not in (SPANISH_FIRST, ENGLISH_FIRST):
        raise ValueError(f"order must be {SPANISH_FIRST!r} or {ENGLISH_FIRST!r}, got {order!r}")

    cards: List[Card] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "\t" not in line:
            continue

        left, right = line.split("\t", 1)
        left, right = left.strip(), right.strip()
        if not left or not right:
            continue

        if order == SPANISH_FIRST:
            cards.append(Card(spanish=left, english=right))
        else:
            cards.append(Card(spanish=right, english=left))

    return cards
