#!/bin/bash
# Render a few frames at FULL final quality before the long final render, and put them side by side.
#   bash lookcheck.sh FIGHT_SCRIPT.py MODELS OUT "186,540,930"
# Catches what the small motion preview hides: colours/materials (a black creature rendering grey),
# lighting, motion blur, effects. Frames go to OUT/look, never into the final frames folder.
set -e
SCRIPT=$(realpath "$1"); MODELS=$(realpath "$2"); OUT=$(realpath -m "$3"); FR=$4
[ -n "$FR" ] || { echo "give frames, e.g. \"186,540,930\" (a hit, a dark moment, the ending)"; exit 2; }
LOOK="$OUT/look"; rm -rf "$LOOK"; mkdir -p "$LOOK"
cd "$(dirname "$SCRIPT")"
t0=$(date +%s)
~/blendervenv/bin/python "$SCRIPT" -- final "$LOOK" "$MODELS" "$FR" > "$OUT/lookcheck.log" 2>&1 || { tail -20 "$OUT/lookcheck.log"; exit 1; }
ins=(); n=0
for f in "$LOOK"/*.png; do ins+=(-i "$f"); n=$((n+1)); done
[ "$n" -gt 0 ] || { echo "no frames rendered; see $OUT/lookcheck.log"; exit 1; }
fc=""; for i in $(seq 0 $((n-1))); do fc+="[$i]scale=360:-1[s$i];"; done
for i in $(seq 0 $((n-1))); do fc+="[s$i]"; done
ffmpeg -v error -y "${ins[@]}" -filter_complex "${fc}hstack=$n" "$OUT/lookcheck.png" 2>/dev/null || cp "$LOOK"/*.png "$OUT/"
echo "lookcheck: $n frames in $(( $(date +%s) - t0 ))s -> $OUT/lookcheck.png"
