#!/bin/bash
# Final cut of Megumi vs SCP-076:  bash megumi_vs_076_finish.sh FRAMES_DIR SFX.wav OUT.mp4
# Cold open = the shadow blast hitting Able (frames 768-788), then captions and credits. Caption times = 0.7 s + frame / 30.
set -e
F=$(realpath "$1"); SFX=$(realpath "$2"); OUT=$(realpath -m "$3")
cd "$(dirname "$0")"
python3 edit.py "$F" m076 "$SFX" "$OUT" --cold 768-788 \
  --text "MEGUMI vs SCP-076@0.7-2.3" --text "“ARE YOU A WARRIOR?”@2.4-3.6" --text "HE ALWAYS COMES BACK@4.0-5.6" \
  --text "“DIVINE DOGS.”@9.8-11.0" --text "TEN SHADOWS@24.8-26.3" --text "“STAY DOWN.”@27.8-28.8" \
  --text "“AGAIN.”@30.9-31.7" --text "ROUND 2.@31.7-32.7" \
  --credit "SCP-076 by Kain Pathos Crow, rewritten by DrClef - SCP Wiki - CC BY-SA 3.0|Megumi model by risqi26@30.9"
