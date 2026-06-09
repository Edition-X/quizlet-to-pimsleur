"""Text-to-speech engines.

Two engines are provided: :class:`SayTTSEngine` wraps the macOS ``say`` command
(offline, built-in), and :class:`GttsTTSEngine` uses gTTS / Google Translate
(more natural, online). Anything implementing the :class:`TTSEngine` protocol can
be swapped in.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
from typing import Callable, List, Optional, Protocol, runtime_checkable

from pydub import AudioSegment
from pydub.silence import detect_leading_silence

from .events import EN, ES

DEFAULT_SPANISH_VOICE = "Mónica"  # es_ES (Spain)
DEFAULT_ENGLISH_VOICE = "Daniel"  # en_GB (British)

# gTTS selects accent via the Google domain (tld), not a named voice.
DEFAULT_SPANISH_TLD = "es"  # Spain
DEFAULT_ENGLISH_TLD = "co.uk"  # British
# Some gTTS voices occasionally mangle a phrase (drawing it out to ~2x length).
# When that happens we re-synthesize on the alternate accent domain.
DEFAULT_SPANISH_FALLBACK_TLD = "com.mx"  # Mexican
DEFAULT_ENGLISH_FALLBACK_TLD = "com"  # US
# Trimmed milliseconds-per-character above this is treated as a glitch.
DEFAULT_MAX_MS_PER_CHAR = 120.0


@runtime_checkable
class TTSEngine(Protocol):
    """Anything that can turn text in a language into an audio segment."""

    def synthesize(self, text: str, lang: str) -> AudioSegment:  # pragma: no cover - protocol
        ...


class SayTTSEngine:
    """TTS backed by the macOS ``say`` binary (offline, built-in)."""

    def __init__(
        self,
        spanish_voice: str = DEFAULT_SPANISH_VOICE,
        english_voice: str = DEFAULT_ENGLISH_VOICE,
        rate: Optional[int] = None,
        say_binary: str = "say",
    ):
        self.spanish_voice = spanish_voice
        self.english_voice = english_voice
        self.rate = rate
        self.say_binary = say_binary

    def voice_for(self, lang: str) -> str:
        if lang == ES:
            return self.spanish_voice
        if lang == EN:
            return self.english_voice
        raise ValueError(f"Unsupported language {lang!r}; expected {EN!r} or {ES!r}")

    def build_command(self, text: str, lang: str, out_path: str) -> List[str]:
        """Build the argv list for ``say`` (no shell, so text needs no escaping)."""
        cmd = [self.say_binary, "-v", self.voice_for(lang)]
        if self.rate is not None:
            cmd += ["-r", str(self.rate)]
        cmd += ["-o", out_path, text]
        return cmd

    def synthesize(self, text: str, lang: str) -> AudioSegment:
        fd, out_path = tempfile.mkstemp(suffix=".aiff")
        os.close(fd)
        try:
            subprocess.run(
                self.build_command(text, lang, out_path),
                check=True,
                capture_output=True,
            )
            return AudioSegment.from_file(out_path, format="aiff")
        finally:
            if os.path.exists(out_path):
                os.unlink(out_path)


def _default_gtts_factory(text: str, lang: str, tld: str):
    # Imported lazily so the package works without gTTS unless this engine is used.
    from gtts import gTTS

    return gTTS(text=text, lang=lang, tld=tld)


def _trim_silence(
    segment: AudioSegment, threshold: float = -45.0, pad_ms: int = 40
) -> AudioSegment:
    """Strip leading/trailing silence, leaving a small pad so onsets aren't clipped.

    gTTS wraps each phrase in ~0.5-1s of silence; trimming it lets the lesson's
    configured pauses control the spacing instead.
    """
    lead = detect_leading_silence(segment, silence_threshold=threshold)
    trail = detect_leading_silence(segment.reverse(), silence_threshold=threshold)
    if lead + trail >= len(segment):
        return segment  # all silence (e.g. test fixtures) — leave untouched
    core = segment[lead : len(segment) - trail]
    pad = AudioSegment.silent(duration=pad_ms, frame_rate=segment.frame_rate)
    return pad + core + pad


class GttsTTSEngine:
    """TTS backed by gTTS (Google Translate). More natural than ``say``; needs
    an internet connection while generating. Accent is chosen via ``tld``.

    Guards against a known gTTS quirk where some voices occasionally render a
    phrase at roughly double its natural length: if the result exceeds
    ``max_ms_per_char``, the phrase is re-synthesized on the fallback accent
    domain and the shorter of the two is kept.
    """

    def __init__(
        self,
        spanish_tld: str = DEFAULT_SPANISH_TLD,
        english_tld: str = DEFAULT_ENGLISH_TLD,
        spanish_fallback_tld: str = DEFAULT_SPANISH_FALLBACK_TLD,
        english_fallback_tld: str = DEFAULT_ENGLISH_FALLBACK_TLD,
        max_ms_per_char: Optional[float] = DEFAULT_MAX_MS_PER_CHAR,
        gtts_factory: Optional[Callable[..., object]] = None,
    ):
        self.spanish_tld = spanish_tld
        self.english_tld = english_tld
        self.spanish_fallback_tld = spanish_fallback_tld
        self.english_fallback_tld = english_fallback_tld
        self.max_ms_per_char = max_ms_per_char
        self._gtts_factory = gtts_factory or _default_gtts_factory

    def lang_params(self, lang: str) -> tuple[str, str]:
        """Return the ``(gtts_lang, tld)`` pair for a given language."""
        if lang == ES:
            return ("es", self.spanish_tld)
        if lang == EN:
            return ("en", self.english_tld)
        raise ValueError(f"Unsupported language {lang!r}; expected {EN!r} or {ES!r}")

    def fallback_tld(self, lang: str) -> str:
        return self.spanish_fallback_tld if lang == ES else self.english_fallback_tld

    def _render(self, text: str, gtts_lang: str, tld: str) -> AudioSegment:
        speech = self._gtts_factory(text=text, lang=gtts_lang, tld=tld)
        fd, out_path = tempfile.mkstemp(suffix=".mp3")
        os.close(fd)
        try:
            speech.save(out_path)
            return _trim_silence(AudioSegment.from_file(out_path, format="mp3"))
        finally:
            if os.path.exists(out_path):
                os.unlink(out_path)

    def _looks_glitched(self, segment: AudioSegment, text: str) -> bool:
        if not self.max_ms_per_char or not text:
            return False
        return len(segment) / len(text) > self.max_ms_per_char

    def synthesize(self, text: str, lang: str) -> AudioSegment:
        gtts_lang, tld = self.lang_params(lang)
        segment = self._render(text, gtts_lang, tld)

        if self._looks_glitched(segment, text):
            fallback = self.fallback_tld(lang)
            if fallback and fallback != tld:
                alternate = self._render(text, gtts_lang, fallback)
                if len(alternate) < len(segment):
                    segment = alternate

        return segment
