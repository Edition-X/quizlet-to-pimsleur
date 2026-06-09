#!/usr/bin/env bash
#
# Generate a Pimsleur-style MP3 from a flashcard text file.
#
# Usage:
#   ./generate.sh <cards.txt> [output.mp3]
#
# Examples:
#   ./generate.sh verbs.txt                 # -> verbs.mp3 next to the input
#   ./generate.sh verbs.txt ~/Desktop/2.mp3 # -> custom output path
#
# Uses the natural gTTS voice (Spain accent) with your preferred timings.
# Pass extra flags straight through, e.g.:
#   ./generate.sh verbs.txt -- --spanish-tld com.mx   # Mexican accent
#
set -euo pipefail

PROJ="$(cd "$(dirname "$0")" && pwd)"

if [ $# -lt 1 ]; then
  echo "Usage: $0 <cards.txt> [output.mp3] [-- extra pimsleur flags]" >&2
  exit 1
fi

# Resolve the input (and optional output) to absolute paths before we cd.
abspath() { python3 -c 'import os,sys; print(os.path.abspath(sys.argv[1]))' "$1"; }

INPUT="$(abspath "$1")"; shift
if [ ! -f "$INPUT" ]; then
  echo "error: no such file: $INPUT" >&2
  exit 1
fi

ARGS=("$INPUT" --engine gtts)

# Optional positional output (anything that isn't the '--' passthrough marker).
if [ $# -ge 1 ] && [ "$1" != "--" ]; then
  ARGS+=(-o "$(abspath "$1")"); shift
fi

# Anything after '--' is passed verbatim to the generator.
if [ $# -ge 1 ] && [ "$1" == "--" ]; then shift; ARGS+=("$@"); fi

cd "$PROJ"
exec ".venv/bin/python" -m pimsleur "${ARGS[@]}"
