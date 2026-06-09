"""Tests for turning a schedule into a flat, ordered list of audio events.

This layer is pure (no audio), so we can assert the exact sequence, the spoken
languages, and the pause lengths that make up each card.
"""

from pimsleur.events import Pause, Speak, build_events
from pimsleur.models import Card, TimingConfig

CARDS = [
    Card(spanish="Hola", english="Hello"),
    Card(spanish="Adiós", english="Goodbye"),
]

TIMING = TimingConfig(pre_spanish_gap=2.0, repeat_gap=2.5, inter_card_gap=1.0, lead_in=0.5)


def test_single_card_produces_full_sequence():
    events = build_events([CARDS[0]], schedule=[0], timing=TIMING)
    assert events == [
        Pause(0.5),  # lead-in (once)
        Speak("Hello", "en"),  # English prompt
        Pause(2.0),  # gap before hearing Spanish
        Speak("Hola", "es"),  # hear the target
        Pause(2.5),  # your window to say it
        Speak("Hola", "es"),  # confirmation
        Pause(1.0),  # before next card
    ]


def test_lead_in_appears_only_once_not_per_card():
    events = build_events(CARDS, schedule=[0, 1], timing=TIMING)
    pause_lengths = [e.seconds for e in events if isinstance(e, Pause)]
    assert pause_lengths.count(0.5) == 1
    assert events[0] == Pause(0.5)


def test_events_follow_schedule_order():
    events = build_events(CARDS, schedule=[1, 0], timing=TIMING)
    spoken = [(e.text, e.lang) for e in events if isinstance(e, Speak)]
    # Card 1 (Adiós/Goodbye) first, then card 0 (Hola/Hello).
    assert spoken == [
        ("Goodbye", "en"),
        ("Adiós", "es"),
        ("Adiós", "es"),
        ("Hello", "en"),
        ("Hola", "es"),
        ("Hola", "es"),
    ]


def test_english_is_spoken_once_and_spanish_twice_per_card():
    events = build_events([CARDS[0]], schedule=[0], timing=TIMING)
    spoken = [(e.text, e.lang) for e in events if isinstance(e, Speak)]
    assert spoken.count(("Hello", "en")) == 1
    assert spoken.count(("Hola", "es")) == 2


def test_zero_length_gaps_are_omitted():
    timing = TimingConfig(pre_spanish_gap=0, repeat_gap=2.0, inter_card_gap=0, lead_in=0)
    events = build_events([CARDS[0]], schedule=[0], timing=timing)
    assert events == [
        Speak("Hello", "en"),
        Speak("Hola", "es"),
        Pause(2.0),
        Speak("Hola", "es"),
    ]


def test_empty_schedule_produces_no_events():
    assert build_events(CARDS, schedule=[], timing=TIMING) == []
