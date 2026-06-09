"""Tests for rendering an event list into an audio segment.

We inject a fake TTS engine that returns fixed-length silence instead of calling
macOS ``say``. That keeps these tests fast, offline, and deterministic while
still exercising concatenation, pause insertion, and the synthesis cache.
"""

from pydub import AudioSegment

from pimsleur.events import Pause, Speak
from pimsleur.render import render_events

SPEAK_MS = 300


class CountingFakeEngine:
    """A TTS engine that returns SPEAK_MS of silence and records every call."""

    def __init__(self):
        self.calls = []

    def synthesize(self, text: str, lang: str) -> AudioSegment:
        self.calls.append((text, lang))
        return AudioSegment.silent(duration=SPEAK_MS)


def test_total_duration_is_speech_plus_pauses():
    events = [Speak("Hello", "en"), Pause(2.0), Speak("Hola", "es")]
    out = render_events(events, CountingFakeEngine())
    assert len(out) == SPEAK_MS + 2000 + SPEAK_MS


def test_pause_renders_as_silence_of_correct_length():
    out = render_events([Pause(1.5)], CountingFakeEngine())
    assert len(out) == 1500


def test_identical_phrases_are_synthesized_once_but_played_each_time():
    engine = CountingFakeEngine()
    events = [Speak("Hola", "es"), Pause(1.0), Speak("Hola", "es")]
    out = render_events(events, engine)
    # Synthesized once thanks to caching...
    assert engine.calls == [("Hola", "es")]
    # ...but heard twice in the output.
    assert len(out) == SPEAK_MS + 1000 + SPEAK_MS


def test_cache_is_keyed_on_both_text_and_language():
    engine = CountingFakeEngine()
    render_events([Speak("no", "en"), Speak("no", "es")], engine)
    assert engine.calls == [("no", "en"), ("no", "es")]


def test_empty_event_list_produces_silent_zero_length_segment():
    out = render_events([], CountingFakeEngine())
    assert len(out) == 0


def test_output_has_consistent_audio_format():
    events = [Speak("Hello", "en"), Pause(0.5), Speak("Hola", "es")]
    out = render_events(events, CountingFakeEngine())
    # A real, exportable mono segment regardless of what the engine handed back.
    assert out.channels == 1
    assert out.frame_rate > 0
