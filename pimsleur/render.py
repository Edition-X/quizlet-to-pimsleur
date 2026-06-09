"""Render an event stream into a single :class:`pydub.AudioSegment`.

Speech is produced by a pluggable TTS engine (anything with a
``synthesize(text, lang) -> AudioSegment`` method). Results are cached per
``(text, lang)`` so a phrase heard several times across the lesson is only
synthesized once. Every segment is conformed to a common audio format before
concatenation so the splices are clean.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Dict, Sequence, Tuple

from pydub import AudioSegment

from .events import Event, Pause, Speak

if TYPE_CHECKING:  # pragma: no cover - typing only
    from .tts import TTSEngine


@dataclass(frozen=True)
class AudioFormat:
    """Target format that every segment is conformed to before concatenation."""

    frame_rate: int = 22050
    channels: int = 1
    sample_width: int = 2  # bytes -> 16-bit PCM


DEFAULT_FORMAT = AudioFormat()


def _conform(segment: AudioSegment, fmt: AudioFormat) -> AudioSegment:
    return (
        segment.set_frame_rate(fmt.frame_rate)
        .set_channels(fmt.channels)
        .set_sample_width(fmt.sample_width)
    )


def render_events(
    events: Sequence[Event],
    engine: "TTSEngine",
    audio_format: AudioFormat = DEFAULT_FORMAT,
) -> AudioSegment:
    """Concatenate ``events`` into one audio segment using ``engine`` for speech."""
    cache: Dict[Tuple[str, str], AudioSegment] = {}
    out = _conform(
        AudioSegment.silent(duration=0, frame_rate=audio_format.frame_rate), audio_format
    )

    for event in events:
        if isinstance(event, Pause):
            segment = AudioSegment.silent(
                duration=int(round(event.seconds * 1000)),
                frame_rate=audio_format.frame_rate,
            )
        elif isinstance(event, Speak):
            key = (event.text, event.lang)
            if key not in cache:
                cache[key] = _conform(engine.synthesize(event.text, event.lang), audio_format)
            segment = cache[key]
        else:  # pragma: no cover - defensive
            raise TypeError(f"Unknown event type: {event!r}")

        out += _conform(segment, audio_format)

    return out
