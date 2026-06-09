"""Tests for the macOS ``say`` TTS engine.

Command construction and voice selection are tested without spawning ``say``.
A single integration test actually invokes ``say`` and is skipped automatically
when it is unavailable (e.g. CI on Linux).
"""

import shutil
import sys

import pytest
from pydub import AudioSegment

from pimsleur.tts import SayTTSEngine

SAY_AVAILABLE = sys.platform == "darwin" and shutil.which("say") is not None


def test_maps_language_to_configured_voice():
    engine = SayTTSEngine(spanish_voice="Mónica", english_voice="Daniel")
    assert engine.voice_for("es") == "Mónica"
    assert engine.voice_for("en") == "Daniel"


def test_unknown_language_raises():
    engine = SayTTSEngine()
    with pytest.raises(ValueError):
        engine.voice_for("fr")


def test_build_command_has_voice_output_and_text():
    engine = SayTTSEngine(spanish_voice="Mónica")
    cmd = engine.build_command("Hola", "es", "/tmp/out.aiff")
    assert cmd[0].endswith("say")
    assert "-v" in cmd and "Mónica" in cmd
    assert "-o" in cmd and "/tmp/out.aiff" in cmd
    # The text is passed as a single argument (never through a shell).
    assert cmd[-1] == "Hola"


def test_build_command_picks_english_voice_for_en():
    engine = SayTTSEngine(english_voice="Daniel")
    cmd = engine.build_command("Hello", "en", "/tmp/out.aiff")
    assert "Daniel" in cmd


def test_build_command_includes_rate_when_set():
    engine = SayTTSEngine(rate=160)
    cmd = engine.build_command("Hola", "es", "/tmp/out.aiff")
    assert "-r" in cmd
    assert "160" in cmd


def test_build_command_omits_rate_when_unset():
    engine = SayTTSEngine()
    cmd = engine.build_command("Hola", "es", "/tmp/out.aiff")
    assert "-r" not in cmd


@pytest.mark.skipif(not SAY_AVAILABLE, reason="macOS 'say' not available")
def test_synthesize_produces_real_audio():
    engine = SayTTSEngine()
    segment = engine.synthesize("hola", "es")
    assert isinstance(segment, AudioSegment)
    assert len(segment) > 0  # produced some audible duration
