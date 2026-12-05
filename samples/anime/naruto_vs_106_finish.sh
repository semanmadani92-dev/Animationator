#!/bin/bash
# Final cut of Naruto vs SCP-106:  bash naruto_vs_106_finish.sh FRAMES_DIR SFX.wav OUT.mp4
# Cold open = the Rasenshuriken impact (frames 504-524), then captions and credits.
set -e
F=$(realpath "$1"); SFX=$(realpath "$2"); OUT=$(realpath -m "$3")
cd "$(dirname "$0")"
python3 edit.py "$F" n106 "$SFX" "$OUT" --cold 504-524 \
  --text "NARUTO vs THE OLD MAN@0.7-3.2" --text "DON'T LET HIM|TOUCH YOU@5.6-7.4" --text "EVERYTHING HE TOUCHES|ROTS@7.6-9.6" \
  --text "WHERE DID HE GO?@9.8-11.2" --text "SHADOW CLONE.@12.1-13.7" --text "RASENSHURIKEN@14.6-16.6" \
  --text "TOO EASY@21.0-22.6" --text "...BEHIND YOU@24.4-26.0" --text "ROUND 2?@27.4-29.6" \
  --credit "SCP-106 - SCP Wiki - CC BY-SA 3.0|Naruto model by Monhoo - CC-BY-4.0@29.7"
