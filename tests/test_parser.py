"""Tests for parsing Quizlet flashcard text into Card objects."""

from pimsleur.models import Card
from pimsleur.parser import parse_cards


def test_parses_single_card():
    cards = parse_cards("Ayer hablé con mi madre.\tYesterday I talked with my mother.")
    assert cards == [
        Card(spanish="Ayer hablé con mi madre.", english="Yesterday I talked with my mother.")
    ]


def test_parses_multiple_cards():
    text = (
        "Hoy he hablado mucho.\tToday I have talked a lot.\n"
        "Dime qué quieres cenar.\tTell me what you want for dinner.\n"
    )
    cards = parse_cards(text)
    assert len(cards) == 2
    assert cards[0].spanish == "Hoy he hablado mucho."
    assert cards[1].english == "Tell me what you want for dinner."


def test_strips_surrounding_whitespace():
    cards = parse_cards("  Hola \t  Hello  ")
    assert cards == [Card(spanish="Hola", english="Hello")]


def test_skips_blank_and_whitespace_only_lines():
    text = "Hola\tHello\n\n   \nAdiós\tGoodbye\n"
    cards = parse_cards(text)
    assert len(cards) == 2


def test_skips_comment_lines():
    text = "# this is a comment\nHola\tHello\n"
    cards = parse_cards(text)
    assert cards == [Card(spanish="Hola", english="Hello")]


def test_skips_malformed_lines_without_tab():
    text = "Hola\tHello\nthis line has no tab\nAdiós\tGoodbye\n"
    cards = parse_cards(text)
    assert len(cards) == 2
    assert cards[0].spanish == "Hola"
    assert cards[1].spanish == "Adiós"


def test_skips_lines_with_empty_side():
    text = "Hola\tHello\n\tEmptySpanish\nGoodOnly\t\n"
    cards = parse_cards(text)
    assert cards == [Card(spanish="Hola", english="Hello")]


def test_keeps_only_first_tab_as_separator():
    # If a definition somehow contains a tab, everything after the first tab is the english side.
    cards = parse_cards("Hola\tHello\tthere")
    assert cards == [Card(spanish="Hola", english="Hello\tthere")]


def test_english_first_order():
    cards = parse_cards("Hello\tHola", order="english-first")
    assert cards == [Card(spanish="Hola", english="Hello")]


def test_empty_input_returns_empty_list():
    assert parse_cards("") == []
    assert parse_cards("\n\n  \n") == []
