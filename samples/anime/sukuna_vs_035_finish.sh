#!/bin/bash
# Final cut of Sukuna vs SCP-035:  bash sukuna_vs_035_finish.sh FRAMES_DIR SFX.wav OUT.mp4
# Cold open = the Fuga impact (frames 428-448), then captions and credits. Caption times = 0.7 s + frame / 30.
set -e
F=$(realpath "$1"); SFX=$(realpath "$2"); OUT=$(realpath -m "$3")
cd "$(dirname "$0")"
python3 edit.py "$F" s035 "$SFX" "$OUT" --cold 428-448 \
  --text "SUKUNA vs SCP-035@0.7-3.2" --text "IT WANTS A BODY@3.5-5.0" --text "“SUCH A STRONG BODY...”@5.4-6.5" --text "“GIVE IT TO ME.”@6.6-7.5" \
  --text "DISMANTLE@7.6-8.9" --text "“CUT ME ALL YOU LIKE.”@9.5-10.8" --text "“THIS BODY IS ALREADY DEAD.”@11.9-13.5" \
  --text "FUGA@13.7-15.2" --text "“YOU CAN'T BREAK ME.”@20.1-21.4" --text "“PUT ME ON.”@26.6-27.8" --text "ROUND 2.@29.6-32.0" \
  --credit "SCP-035 - SCP Wiki - CC BY-SA 3.0|Sukuna (Yuji) model by risqi26@30.4"
