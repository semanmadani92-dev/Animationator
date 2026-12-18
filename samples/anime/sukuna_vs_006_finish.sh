#!/bin/bash
# Final cut of Sukuna vs SCP-006:  bash sukuna_vs_006_finish.sh FRAMES_DIR SFX.wav OUT.mp4
# Cold open = the Fuga impact (frames 428-448), then captions and credits. Caption times = 0.7 s + frame / 30.
set -e
F=$(realpath "$1"); SFX=$(realpath "$2"); OUT=$(realpath -m "$3")
cd "$(dirname "$0")"
python3 edit.py "$F" s006 "$SFX" "$OUT" --cold 428-448 \
  --text "SUKUNA vs SCP-006@0.7-1.9" --text "“HIT ME ALL|YOU WANT...”@2.0-2.9" --text "“IT HEALS.”@3.0-3.8" \
  --text "THE SPRING HEALS|ANYTHING@4.0-5.8" --text "DISMANTLE@7.2-8.0" --text "CLOSED IN|SECONDS@8.1-9.4" \
  --text "“SEE? ALREADY GONE.”@9.6-11.0" --text "“IT HEALS CUTS?”@11.8-12.7" --text "“THEN BURN.”@12.8-13.9" \
  --text "FUGA@14.0-15.4" --text "“SO THAT'S WHY|THEY BURN YOU.”@17.1-18.9" \
  --text "PROCEDURE 006-XI-12@19.1-20.8" --text "STAFF ARE TOLD:|TOXIC SPILL@21.0-22.5" \
  --text "...WAIT.@23.6-24.8" --text "“STILL HEALING?”@27.0-27.9" --text "“INTERESTING.”@28.0-29.2" \
  --text "IS HE REALLY|DEAD?@29.4-31.4" \
  --credit "SCP-006 - SCP Wiki - CC BY-SA 3.0|Sukuna (Yuji) model by risqi26@29.6"
