"""Command-line entry point: a flashcard file in, a Pimsleur-style MP3 out."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Callable, List, Optional, Sequence

from pydub import AudioSegment

from .events import build_events
from .models import Card, TimingConfig
from .parser import ENGLISH_FIRST, SPANISH_FIRST, parse_cards
from .render import DEFAULT_FORMAT, AudioFormat, render_events
from .scheduler import build_schedule
from .tts import (
    DEFAULT_ENGLISH_TLD,
    DEFAULT_ENGLISH_VOICE,
    DEFAULT_SPANISH_TLD,
    DEFAULT_SPANISH_VOICE,
    GttsTTSEngine,
    SayTTSEngine,
    TTSEngine,
)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pimsleur",
        description="Turn a Quizlet flashcard text file into a Pimsleur-style "
        "spaced-repetition MP3 (English prompt, pause, Spanish, pause to repeat, Spanish).",
    )
    parser.add_argument("input", help="Path to the tab-separated flashcard .txt file.")
    parser.add_argument(
        "-o",
        "--output",
        default=None,
        help="Output MP3 path (default: input file with a .mp3 extension).",
    )
    parser.add_argument(
        "-r",
        "--repetitions",
        type=int,
        default=3,
        help="How many times each card is heard (default: 3).",
    )
    parser.add_argument(
        "--engine",
        choices=["say", "gtts"],
        default="say",
        help="TTS backend: 'say' (macOS, offline) or 'gtts' "
        "(Google Translate, more natural, needs internet). Default: say.",
    )
    parser.add_argument(
        "--spanish-voice",
        default=DEFAULT_SPANISH_VOICE,
        help=f"[say] voice for Spanish (default: {DEFAULT_SPANISH_VOICE}).",
    )
    parser.add_argument(
        "--english-voice",
        default=DEFAULT_ENGLISH_VOICE,
        help=f"[say] voice for English (default: {DEFAULT_ENGLISH_VOICE}).",
    )
    parser.add_argument(
        "--rate",
        type=int,
        default=None,
        help="[say] speaking rate in words/minute (default: natural rate).",
    )
    parser.add_argument(
        "--spanish-tld",
        default=DEFAULT_SPANISH_TLD,
        help=f"[gtts] accent domain for Spanish, e.g. 'es' (Spain) or "
        f"'com.mx' (Mexico). Default: {DEFAULT_SPANISH_TLD}.",
    )
    parser.add_argument(
        "--english-tld",
        default=DEFAULT_ENGLISH_TLD,
        help=f"[gtts] accent domain for English (default: {DEFAULT_ENGLISH_TLD}).",
    )
    parser.add_argument(
        "--pre-gap",
        type=float,
        default=2.0,
        help="Seconds of silence after the English prompt (default: 2.0).",
    )
    parser.add_argument(
        "--repeat-gap",
        type=float,
        default=2.5,
        help="Seconds for you to say it aloud before the confirmation (default: 2.5).",
    )
    parser.add_argument(
        "--inter-gap",
        type=float,
        default=3.0,
        help="Seconds of silence after a card before the next one (default: 3.0).",
    )
    parser.add_argument(
        "--lead-in",
        type=float,
        default=0.5,
        help="Seconds of silence at the very start (default: 0.5).",
    )
    parser.add_argument(
        "--order",
        choices=[SPANISH_FIRST, ENGLISH_FIRST],
        default=ENGLISH_FIRST,
        help="Which side comes before the tab in the input (default: english-first).",
    )
    parser.add_argument(
        "--gaps",
        default=None,
        help="Comma-separated graduated gaps, e.g. '3,6,12'. "
        "Needs at least (repetitions - 1) values. Default: auto.",
    )
    return parser


def default_output_path(input_path: str) -> str:
    return str(Path(input_path).with_suffix(".mp3"))


def parse_gaps(gaps: Optional[str]) -> Optional[List[int]]:
    if not gaps:
        return None
    return [int(part) for part in gaps.split(",") if part.strip()]


def build_lesson_audio(
    cards: Sequence[Card],
    *,
    repetitions: int,
    timing: TimingConfig,
    engine: TTSEngine,
    gaps: Optional[List[int]] = None,
    audio_format: AudioFormat = DEFAULT_FORMAT,
) -> AudioSegment:
    """Parse -> schedule -> events -> rendered audio. The whole pipeline in one call."""
    schedule = build_schedule(len(cards), repetitions=repetitions, gaps=gaps)
    events = build_events(cards, schedule, timing)
    return render_events(events, engine, audio_format)


def _default_engine_factory(args: argparse.Namespace) -> TTSEngine:
    if args.engine == "gtts":
        return GttsTTSEngine(
            spanish_tld=args.spanish_tld,
            english_tld=args.english_tld,
        )
    return SayTTSEngine(
        spanish_voice=args.spanish_voice,
        english_voice=args.english_voice,
        rate=args.rate,
    )


def _format_duration(milliseconds: int) -> str:
    total_seconds = int(round(milliseconds / 1000.0))
    minutes, seconds = divmod(total_seconds, 60)
    return f"{minutes}m{seconds:02d}s"


def main(
    argv: Optional[Sequence[str]] = None,
    engine_factory: Optional[Callable[[argparse.Namespace], TTSEngine]] = None,
) -> int:
    args = build_arg_parser().parse_args(argv)

    input_path = Path(args.input)
    if not input_path.is_file():
        print(f"error: input file not found: {args.input}", file=sys.stderr)
        return 2

    cards = parse_cards(input_path.read_text(encoding="utf-8"), order=args.order)
    if not cards:
        print(
            "error: no cards found — expected lines like 'Spanish<TAB>English'",
            file=sys.stderr,
        )
        return 1

    try:
        timing = TimingConfig(
            pre_spanish_gap=args.pre_gap,
            repeat_gap=args.repeat_gap,
            inter_card_gap=args.inter_gap,
            lead_in=args.lead_in,
        )
        gaps = parse_gaps(args.gaps)
        schedule = build_schedule(len(cards), repetitions=args.repetitions, gaps=gaps)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    events = build_events(cards, schedule, timing)
    engine = (engine_factory or _default_engine_factory)(args)
    output_path = args.output or default_output_path(args.input)

    print(
        f"Building lesson from {len(cards)} cards "
        f"x {args.repetitions} reps = {len(schedule)} presentations..."
    )
    audio = render_events(events, engine)
    audio.export(output_path, format="mp3")

    print(
        f"Wrote {output_path}  "
        f"({len(cards)} cards, {len(schedule)} presentations, {_format_duration(len(audio))})"
    )
    return 0
