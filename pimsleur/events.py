"""Flatten a schedule of cards into an ordered list of audio events.

An "event" is either something to *speak* (text + language) or a *pause* of a
given length. Keeping this step pure — no audio synthesis here — lets us test
the exact sequence, languages, and timings of a lesson without touching ffmpeg.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Sequence, Union

from .models import Card, TimingConfig

EN = "en"
ES = "es"


@dataclass(frozen=True)
class Speak:
    """Speak ``text`` in language ``lang`` (``"en"`` or ``"es"``)."""

    text: str
    lang: str


@dataclass(frozen=True)
class Pause:
    """A silent gap of ``seconds`` seconds."""

    seconds: float


Event = Union[Speak, Pause]


def build_events(
    cards: Sequence[Card],
    schedule: Sequence[int],
    timing: TimingConfig,
) -> List[Event]:
    """Expand a presentation schedule into the full event stream.

    Each presented card becomes:
        English -> pause -> Spanish -> pause -> Spanish -> pause

    A single lead-in pause is added at the very start. Zero-length pauses are
    omitted so the rendered audio has no empty splices.
    """
    events: List[Event] = []
    if not schedule:
        return events

    def pause(seconds: float) -> None:
        if seconds > 0:
            events.append(Pause(seconds))

    pause(timing.lead_in)

    for card_index in schedule:
        card = cards[card_index]
        events.append(Speak(card.english, EN))
        pause(timing.pre_spanish_gap)
        events.append(Speak(card.spanish, ES))
        pause(timing.repeat_gap)
        events.append(Speak(card.spanish, ES))
        pause(timing.inter_card_gap)

    return events
