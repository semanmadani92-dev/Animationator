#!/bin/bash
# Final cut of Gojo vs SCP-009:  bash gojo_vs_009_finish.sh FRAMES_DIR SFX.wav OUT.mp4
# Cold open = the runaway freeze bursting out of the tank (frames 310-330), then captions and credits.
# Caption times = 0.7 s + frame / 30.
set -e
F=$(realpath "$1"); SFX=$(realpath "$2"); OUT=$(realpath -m "$3")
cd "$(dirname "$0")"
python3 edit.py "$F" g009 "$SFX" "$OUT" --cold 310-330 \
  --text "GOJO vs SCP-009@0.7-2.9" --text "IT TURNS WATER|INTO MORE OF IT@3.6-6.3" \
  --text "INFINITY@7.0-8.2" --text "RED@10.3-11.2" --text "HEAT MAKES IT|WORSE@11.4-13.4" \
  --text "SPRINKLERS ON@13.3-14.9" --text "EVERY DROP IT TOUCHES|TURNS RED@18.6-21.2" \
  --text "HOLLOW PURPLE@22.7-24.4" --text "ERASED.@24.8-26.2" \
  --text "IF HE DROPS INFINITY...@27.4-29.0" --text "HOW LONG CAN|HE HOLD IT?@31.0-32.7" \
  --credit "SCP-009 by Chameleon X - SCP Wiki - CC BY-SA 3.0|Gojo model by risqi26@30.4"
