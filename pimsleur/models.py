"""Core data types shared across the package."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Card:
    """A single flashcard: a Spanish phrase paired with its English meaning."""

    spanish: str
    english: str


@dataclass(frozen=True)
class TimingConfig:
    """Durations (in seconds) that shape each card's audio.

    Per-card sequence is:
        English  ->  pre_spanish_gap  ->  Spanish  ->  repeat_gap  ->  Spanish  ->  inter_card_gap

    The first Spanish lets you hear the target; ``repeat_gap`` is your window to say
    it aloud; the second Spanish confirms whether you were right.
    """

    pre_spanish_gap: float = 2.0  # silence after the English prompt
    repeat_gap: float = 2.5  # your window to attempt the Spanish
    inter_card_gap: float = 3.0  # pause after the card before the next one starts
    lead_in: float = 0.5  # silence at the very start of the track

    def __post_init__(self) -> None:
        for field_name in ("pre_spanish_gap", "repeat_gap", "inter_card_gap", "lead_in"):
            value = getattr(self, field_name)
            if value < 0:
                raise ValueError(f"{field_name} must be >= 0, got {value!r}")
