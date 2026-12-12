#!/bin/bash
# Final cut of Yuji vs SCP-1471:  bash yuji_vs_1471_finish.sh FRAMES_DIR SFX.wav OUT.mp4
# Cold open = the Black Flash landing (frames 694-714), then captions and credits. Caption times = 0.7 s + frame / 30.
set -e
F=$(realpath "$1"); SFX=$(realpath "$2"); OUT=$(realpath -m "$3")
cd "$(dirname "$0")"
python3 edit.py "$F" y1471 "$SFX" "$OUT" --cold 694-714 \
  --text "YUJI vs SCP-1471@0.7-2.6" --text "“SO YOU'RE THE ONE IN ALL THE PICTURES.”@3.5-5.6" \
  --text "IT'S IN EVERY PHOTO@10.7-12.0" --text "“I DON'T NEED TO SEE YOU.”@12.0-13.4" \
  --text "DIVERGENT FIST@21.1-22.4" --text "“BLACK FLASH.”@22.9-24.0" --text "GONE?@26.2-27.4" \
  --text "IT'S STILL IN THE PICTURE.@31.3-33.4" \
  --credit "SCP-1471 by LurkD - SCP Wiki - CC BY-SA 3.0|Yuji model by risqi26@31.0"
