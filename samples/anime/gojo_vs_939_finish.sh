#!/bin/bash
# Final cut of Gojo vs SCP-939:  bash gojo_vs_939_finish.sh FRAMES_DIR SFX.wav OUT.mp4
# Cold open = the Hollow Purple impact (frames 609-629), then captions and credits. Caption times = 0.7 s + frame / 30.
set -e
F=$(realpath "$1"); SFX=$(realpath "$2"); OUT=$(realpath -m "$3")
cd "$(dirname "$0")"
python3 edit.py "$F" g939 "$SFX" "$OUT" --cold 609-629 \
  --text "GOJO vs SCP-939@0.7-3.2" --text "INFINITY@4.2-5.6" --text "“HELP ME...”@6.8-8.0" \
  --text "IT COPIES VOICES@8.1-9.6" --text "BLUE@10.5-11.7" --text "RED@13.1-14.3" --text "“SATORU...”@15.9-17.3" \
  --text "HOLLOW PURPLE@19.0-21.0" --text "THAT'S IT?@22.2-23.8" --text "“SATORU...”@26.0-27.4" --text "ROUND 2.@30.0-32.6" \
  --credit "SCP-939 - SCP Wiki - CC BY-SA 3.0|Gojo model by risqi26@31.0"
