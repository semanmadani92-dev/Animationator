#!/bin/bash
# Final cut of Megumi vs SCP-2521:  bash megumi_vs_2521_finish.sh FRAMES_DIR SFX.wav OUT.mp4
# Cold open = the arms taking Megumi (frames 822-842), then captions and credits. Caption times = 0.7 s + frame / 30.
set -e
F=$(realpath "$1"); SFX=$(realpath "$2"); OUT=$(realpath -m "$3")
cd "$(dirname "$0")"
python3 edit.py "$F" m2521 "$SFX" "$OUT" --cold 822-842 \
  --text "MEGUMI vs SCP-2521@0.7-1.9" --text "“SCP-2521 IS|A BLACK, THIN-”@2.0-4.0" \
  --text "IT TAKES ANYONE|WHO DESCRIBES IT@4.4-6.4" --text "“DIVINE DOGS.”@6.6-7.6" \
  --text "IT DOESN'T CARE|ABOUT FIGHTS@12.0-13.6" --text "ONLY WORDS@13.7-14.8" \
  --text "NOT EVEN HURT@23.4-24.8" --text "“WHAT ARE YOU?”@25.2-26.3" --text "“BLACK...|LONG ARMS...”@26.5-28.4" \
  --text "HE DESCRIBED IT.@28.6-30.2" --text "ONLY PICTURES|ARE SAFE@31.4-32.4" --text "DON'T DESCRIBE IT|IN THE COMMENTS@32.5-33.7" \
  --credit "SCP-2521 by LurkD - SCP Wiki - CC BY-SA 3.0|Megumi model by risqi26@31.4"
