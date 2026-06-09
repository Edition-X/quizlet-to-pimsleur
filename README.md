# quizlet-to-pimsleur

[![CI](https://github.com/Edition-X/quizlet-to-pimsleur/actions/workflows/ci.yml/badge.svg)](https://github.com/Edition-X/quizlet-to-pimsleur/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Turn a tab-separated **Quizlet flashcard file** into a **Pimsleur-style,
spaced-repetition MP3** you can learn from hands-free — in the car, walking, or
doing the dishes.

For every card you hear:

```
English prompt → (2s) → Spanish → (2.5s: say it aloud) → Spanish again → (3s)
```

Cards are interleaved with **graduated interval recall**: you meet a few new
phrases, then earlier ones resurface just as you're about to forget them — each
heard several times, never twice in a row. That forces recall instead of parroting.

▶ **Hear a sample:** [`samples/demo.mp3`](samples/demo.mp3)

## Why

Quizlet is great for *reading* flashcards, but you can't use it while driving.
Pimsleur's audio method is great for hands-free practice, but you can't feed it
your own vocabulary. This bridges the two: your Quizlet deck → a Pimsleur-style
audio lesson.

## Features

- **Bring your own deck** — any tab-separated `term⇥translation` file (Quizlet's export format).
- **Graduated interval recall** — interleaved spaced repetition; deterministic and unit-tested.
- **Natural voices** — macOS `say` (offline) or gTTS / Google Translate (more natural), with a
  self-healing fallback for gTTS's occasional phrase-lengthening glitches.
- **Native accents** — Spain or Latin-American Spanish (voices/accents are configurable).
- **Tunable pacing** — every pause is a flag.

## Requirements

- **Python 3.10+**
- **[ffmpeg](https://ffmpeg.org)** — used by `pydub` to write MP3s (`brew install ffmpeg` or `apt install ffmpeg`).
- For the **`say`** engine: **macOS** (the built-in voice). On Linux/Windows, use `--engine gtts`.

## Install

```bash
git clone https://github.com/Edition-X/quizlet-to-pimsleur.git
cd quizlet-to-pimsleur
python3 -m venv .venv && source .venv/bin/activate
pip install -e .            # append ".[dev]" to also get the test/lint tools
```

## Usage

Easiest — the wrapper (natural gTTS voice + sensible pacing baked in):

```bash
./generate.sh path/to/cards.txt          # -> path/to/cards.mp3
./generate.sh cards.txt out.mp3          # custom output path
```

Or the installed command / module directly:

```bash
pimsleur example.txt --engine gtts -o example.mp3
python -m pimsleur example.txt --engine gtts -o example.mp3
```

Then drop the `.mp3` on your phone (AirDrop → *Save to Files*, or into Apple Music for CarPlay).

### Input format

One card per line, the two sides separated by a single **TAB** (Quizlet's default export):

```
Yesterday I talked with my mother.	Ayer hablé con mi madre.
Tell me what you want for dinner.	Dime qué quieres cenar.
```

English first by default (use `--order spanish-first` if yours is reversed).
Blank lines, `#` comments, and malformed lines are skipped. See
[`example.txt`](example.txt) for a full deck.

### Options

| Flag | Default | Meaning |
|------|---------|---------|
| `-o, --output` | `<input>.mp3` | Output MP3 path |
| `-r, --repetitions` | `3` | How many times each card is heard |
| `--engine` | `say` | `say` (offline, macOS) or `gtts` (more natural, needs internet) |
| `--pre-gap` | `2.0` | Seconds after the English prompt |
| `--repeat-gap` | `2.5` | Your window to say it before the confirmation |
| `--inter-gap` | `3.0` | Seconds after a card before the next one |
| `--lead-in` | `0.5` | Silence at the very start |
| `--spanish-voice` | `Mónica` | `[say]` voice (e.g. `Paulina` for Mexico) |
| `--english-voice` | `Daniel` | `[say]` voice |
| `--rate` | natural | `[say]` words/min (e.g. `150` = slower) |
| `--spanish-tld` | `es` | `[gtts]` accent (`es`=Spain, `com.mx`=Mexico) |
| `--english-tld` | `co.uk` | `[gtts]` accent |
| `--order` | `english-first` | Or `spanish-first` |
| `--gaps` | auto (`3,6,12,…`) | Custom graduated gaps, comma-separated |

List available `say` voices with `say -v '?'`.

### Voices & naturalness

The default `say` voices are the built-in "compact" ones and sound robotic.
More natural options, in increasing quality:

1. **Enhanced Apple voice** (free, offline): *System Settings → Accessibility →
   Spoken Content → System Voice → Manage Voices* → download *Spanish (Spain) —
   Mónica (Enhanced)*, then `--spanish-voice "Mónica (Enhanced)"`.
2. **gTTS** (free, needs internet): `--engine gtts` — Google Translate's voice,
   clearly more natural. Silence around each phrase is trimmed so your configured
   pauses control the spacing, and any phrase a voice renders at ~2× length is
   automatically re-synthesized on the alternate accent.

```bash
pimsleur example.txt --engine gtts                      # Spain
pimsleur example.txt --engine gtts --spanish-tld com.mx # Mexican accent
```

### Tuning the length

Three reps of a 60-card deck is ~40 minutes. To shorten:

```bash
pimsleur example.txt --engine gtts -r 2 --repeat-gap 2 --inter-gap 1.5
```

## How it works

Small, single-purpose modules — each unit-tested:

| Module | Responsibility |
|--------|----------------|
| `parser.py` | Quizlet text → `Card` list |
| `scheduler.py` | Graduated interval recall → interleaved play order |
| `events.py` | Schedule + timing → ordered (speak / pause) events *(pure)* |
| `render.py` | Events + TTS engine → audio (caches each phrase) |
| `tts.py` | `say` + gTTS engines (voice selection, glitch fallback) |
| `cli.py` | Argument parsing + pipeline wiring |

Keeping the testable logic (parsing, scheduling, sequencing) free of any audio
dependency means the suite runs offline in under a second; a fake TTS engine
stands in for real speech, and the one `say` integration test self-skips when
unavailable.

## Development

```bash
pip install -e ".[dev]"
pytest          # the full test suite, offline
ruff check .
```

## License

[MIT](LICENSE) © Daniel Kelly
