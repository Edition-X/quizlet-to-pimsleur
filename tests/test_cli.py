"""Tests for argument parsing and the end-to-end CLI wiring.

A fake TTS engine is injected so these run offline; MP3 export itself is real
(ffmpeg is available) so we prove a playable file is actually written.
"""


from pydub import AudioSegment

from pimsleur.cli import (
    _default_engine_factory,
    build_arg_parser,
    build_lesson_audio,
    default_output_path,
    main,
)
from pimsleur.models import Card, TimingConfig
from pimsleur.tts import GttsTTSEngine, SayTTSEngine

SPEAK_MS = 200


class FakeEngine:
    def __init__(self):
        self.calls = []

    def synthesize(self, text, lang):
        self.calls.append((text, lang))
        return AudioSegment.silent(duration=SPEAK_MS)


# --- argument parsing ------------------------------------------------------


def test_defaults():
    args = build_arg_parser().parse_args(["deck.txt"])
    assert args.input == "deck.txt"
    assert args.output is None
    assert args.repetitions == 3
    assert args.spanish_voice == "Mónica"
    assert args.english_voice == "Daniel"
    assert args.order == "english-first"
    assert args.engine == "say"
    assert args.pre_gap == 2.0 and args.repeat_gap == 2.5 and args.inter_gap == 3.0


def test_engine_factory_selects_backend():
    say_args = build_arg_parser().parse_args(["deck.txt"])
    assert isinstance(_default_engine_factory(say_args), SayTTSEngine)

    gtts_args = build_arg_parser().parse_args(
        ["deck.txt", "--engine", "gtts", "--spanish-tld", "com.mx"]
    )
    engine = _default_engine_factory(gtts_args)
    assert isinstance(engine, GttsTTSEngine)
    assert engine.spanish_tld == "com.mx"


def test_overrides():
    args = build_arg_parser().parse_args(
        [
            "deck.txt",
            "-o",
            "lesson.mp3",
            "-r",
            "4",
            "--spanish-voice",
            "Paulina",
            "--gaps",
            "2,4,8",
            "--order",
            "english-first",
        ]
    )
    assert args.output == "lesson.mp3"
    assert args.repetitions == 4
    assert args.spanish_voice == "Paulina"
    assert args.gaps == "2,4,8"
    assert args.order == "english-first"


def test_default_output_path_swaps_extension():
    assert default_output_path("decks/verbs.txt").endswith("verbs.mp3")


# --- orchestration ---------------------------------------------------------


def test_build_lesson_audio_wires_schedule_events_and_render():
    cards = [Card(spanish="Hola", english="Hello")]
    timing = TimingConfig(pre_spanish_gap=0, repeat_gap=0, inter_card_gap=0, lead_in=0)
    engine = FakeEngine()
    audio = build_lesson_audio(cards, repetitions=1, timing=timing, engine=engine)
    # One card, 1 rep => English + Spanish + Spanish = 3 spoken segments.
    assert len(audio) == 3 * SPEAK_MS
    # ...but only two unique phrases synthesized (cache hit on the repeated Spanish).
    assert engine.calls == [("Hello", "en"), ("Hola", "es")]


# --- full CLI run ----------------------------------------------------------


def test_main_writes_a_playable_mp3(tmp_path, capsys):
    deck = tmp_path / "deck.txt"
    deck.write_text("Hola\tHello\nAdiós\tGoodbye\n", encoding="utf-8")
    out = tmp_path / "out.mp3"

    rc = main(
        [
            str(deck),
            "-o",
            str(out),
            "-r",
            "2",
            "--pre-gap",
            "0",
            "--repeat-gap",
            "0",
            "--inter-gap",
            "0",
            "--lead-in",
            "0",
        ],
        engine_factory=lambda args: FakeEngine(),
    )

    assert rc == 0
    assert out.exists() and out.stat().st_size > 0
    # Re-loadable as audio.
    assert len(AudioSegment.from_file(out, format="mp3")) > 0
    output = capsys.readouterr().out
    assert "2 cards" in output


def test_main_errors_when_input_missing(tmp_path, capsys):
    rc = main([str(tmp_path / "nope.txt")], engine_factory=lambda args: FakeEngine())
    assert rc != 0
    assert "not found" in capsys.readouterr().err.lower()


def test_main_errors_when_no_cards(tmp_path, capsys):
    deck = tmp_path / "empty.txt"
    deck.write_text("# only comments\n\n", encoding="utf-8")
    rc = main([str(deck)], engine_factory=lambda args: FakeEngine())
    assert rc != 0
    assert "no cards" in capsys.readouterr().err.lower()
