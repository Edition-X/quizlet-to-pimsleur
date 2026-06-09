"""Tests for the gTTS (Google Translate) TTS engine.

gTTS hits the network, so we inject a fake factory and never call Google in the
tests. We only verify that the right language/accent params are passed and that
a real AudioSegment comes back.
"""

import pytest
from pydub import AudioSegment
from pydub.generators import Sine

from pimsleur.tts import GttsTTSEngine


class FakeGtts:
    """Stand-in for gtts.gTTS: .save() writes a short silent mp3."""

    def __init__(self, text, lang, tld):
        self.text, self.lang, self.tld = text, lang, tld

    def save(self, path):
        AudioSegment.silent(duration=250).export(path, format="mp3")


def make_engine(**kwargs):
    calls = []

    def factory(text, lang, tld):
        calls.append({"text": text, "lang": lang, "tld": tld})
        return FakeGtts(text, lang, tld)

    return GttsTTSEngine(gtts_factory=factory, **kwargs), calls


def test_spanish_uses_es_lang_and_spain_tld_by_default():
    engine, calls = make_engine()
    engine.synthesize("Hola", "es")
    assert calls == [{"text": "Hola", "lang": "es", "tld": "es"}]


def test_english_uses_en_lang_and_uk_tld_by_default():
    engine, calls = make_engine()
    engine.synthesize("Hello", "en")
    assert calls == [{"text": "Hello", "lang": "en", "tld": "co.uk"}]


def test_accent_tlds_are_configurable():
    engine, calls = make_engine(spanish_tld="com.mx")  # Mexican accent
    engine.synthesize("Hola", "es")
    assert calls[0]["tld"] == "com.mx"


def test_unknown_language_raises():
    engine, _ = make_engine()
    with pytest.raises(ValueError):
        engine.synthesize("bonjour", "fr")


def test_synthesize_returns_real_audio_segment():
    engine, _ = make_engine()
    segment = engine.synthesize("Hola", "es")
    assert isinstance(segment, AudioSegment)
    assert len(segment) > 0


# --- glitch fallback (the "Ayer hablé con mi madre" bug) ------------------


class ToneGtts:
    """Stand-in for gtts.gTTS whose .save() writes an audible tone of a chosen
    length, so silence-trimming and length checks behave like real audio."""

    def __init__(self, ms):
        self.ms = ms

    def save(self, path):
        Sine(330).to_audio_segment(duration=self.ms).export(path, format="mp3")


def tone_engine(durations_by_tld, **kwargs):
    """Engine whose synthesis length depends on the accent domain (tld)."""
    calls = []

    def factory(text, lang, tld):
        calls.append(tld)
        assert tld in durations_by_tld, f"unexpected tld {tld!r}"
        return ToneGtts(durations_by_tld[tld])

    return GttsTTSEngine(gtts_factory=factory, **kwargs), calls


GLITCH_TEXT = "Ayer hablé con mi madre."  # 24 chars


def test_falls_back_to_alternate_accent_when_primary_is_glitched():
    # Spain renders it at ~4s (glitch); Mexico at ~1.5s.
    engine, calls = tone_engine({"es": 4000, "com.mx": 1500}, max_ms_per_char=120)
    segment = engine.synthesize(GLITCH_TEXT, "es")
    assert "es" in calls and "com.mx" in calls  # both accents tried
    assert len(segment) < 2500  # kept the short, correct one


def test_keeps_primary_when_fallback_is_not_shorter():
    engine, calls = tone_engine({"es": 4000, "com.mx": 5000}, max_ms_per_char=120)
    segment = engine.synthesize(GLITCH_TEXT, "es")
    assert "com.mx" in calls  # fallback attempted
    assert len(segment) > 3500  # but primary was shorter, so kept


def test_no_fallback_when_primary_is_normal_length():
    # Only "es" is offered; if a fallback were attempted the fake would assert.
    engine, calls = tone_engine({"es": 1800}, max_ms_per_char=120)
    engine.synthesize(GLITCH_TEXT, "es")
    assert calls == ["es"]


def test_english_uses_its_own_fallback_domain():
    engine, calls = tone_engine({"co.uk": 4000, "com": 1500}, max_ms_per_char=120)
    engine.synthesize("Hello.", "en")  # short text -> glitch ratio high
    assert calls[0] == "co.uk" and "com" in calls


def test_fallback_can_be_disabled_with_none_threshold():
    engine, calls = tone_engine({"es": 4000}, max_ms_per_char=None)
    engine.synthesize(GLITCH_TEXT, "es")
    assert calls == ["es"]  # no glitch check, no fallback
