#!/bin/bash
# One command per step for a fight built on fight_template.py:
#   bash make_fight.sh SCRIPT OUT MODELS check     glitch check (no render); stops here if there are problems
#   bash make_fight.sh SCRIPT OUT MODELS motion    check + soundtrack + fast full-motion preview with sound (on twos)
#   bash make_fight.sh SCRIPT OUT MODELS final     soundtrack + final render (resumable: run it again after a restart)
# Env: VO_DIR (voice lines for beats.json "lines"), VS_TWOS=1 (final on twos: about half the render time).
# OUT gets: beats.json, sfx.wav, motion/<prefix>_motion.mp4, frames/<prefix>_NNNN.png
set -e
SCRIPT=$(realpath "$1"); OUT=$(realpath -m "$2"); MODELS=$(realpath "$3"); STEP=$4
HERE=$(dirname "$(realpath "$0")"); BL=~/blendervenv/bin/python; PY=~/llvenv/bin/python
mkdir -p "$OUT"; cd "$HERE"
check() {
  $BL "$SCRIPT" -- check "$OUT" "$MODELS" > "$OUT/check.log" 2>&1 || { tail -20 "$OUT/check.log"; exit 1; }
  grep -E "spacing|contact|autocam|CHECK|  - " "$OUT/check.log" | head -40
  grep -q "^CHECK 0 problems" "$OUT/check.log" || { echo "fix the problems above first"; exit 1; }
}
sound() { $PY beat_sfx.py "$OUT/beats.json" "$OUT/sfx.wav" ${VO_DIR:+"$VO_DIR"} | tail -1; }
case "$STEP" in
  check)  check ;;
  motion) check; sound
          VS_TWOS=1 VS_AUDIO="$OUT/sfx.wav" $BL "$SCRIPT" -- motion "$OUT/motion" "$MODELS" > "$OUT/motion.log" 2>&1
          grep MOTION "$OUT/motion.log" ;;
  final)  sound
          $BL "$SCRIPT" -- final "$OUT/frames" "$MODELS" >> "$OUT/final.log" 2>&1
          echo "frames: $(ls "$OUT/frames" | grep -c png)" ;;
  *) echo "step: check | motion | final"; exit 2 ;;
esac
