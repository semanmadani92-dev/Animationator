#!/bin/bash
# Final cut of Gojo vs SCP-023:  bash gojo_vs_023_finish.sh FRAMES_DIR SFX.wav OUT.mp4
# Cold open = it rears up over him, paws on Infinity (frames 330-350), then captions and credits. Caption times = 0.7 s + frame / 30.
set -e
F=$(realpath "$1"); SFX=$(realpath "$2"); OUT=$(realpath -m "$3")
cd "$(dirname "$0")"
LIM="${OUT%.mp4}_lim.wav"; ffmpeg -v error -y -i "$SFX" -af "aresample=192000,alimiter=limit=0.7:attack=1:release=60:level=false,aresample=48000" "$LIM"
python3 edit.py "$F" g023 "$LIM" "$OUT" --cold 330-350 \
  --text "GOJO vs SCP-023@0.7-1.95" --text "“DON'T LOOK IN ITS EYES?|NO PROBLEM.”@2.0-4.1" --text "IT WALKS|THROUGH WALLS@4.6-6.0" \
  --text "ONE LOOK =|DEAD IN 1 YEAR@7.4-8.4" --text "“STARE ALL|YOU WANT.”@8.5-10.2" --text "INFINITY@10.4-11.6" \
  --text "“BAD DOG.”@13.3-14.4" --text " | |BEHIND HIM...@15.2-16.2" --text "“GO LIE DOWN!”@18.8-20.0" --text "RED PUSHES@20.05-21.2" \
  --text "“COME HERE, BOY.”@21.8-22.9" --text "BLUE PULLS@23.0-24.2" --text "RUBBER PLUGS.|NO MORE EYES.@24.9-25.5" --text "“GOOD BOY.”@25.6-26.6" \
  --text "HE NEVER LOOKED.@26.7-27.6" --text "BUT YOU DID.@29.3-30.2" --text "SEE YOU|IN 1 YEAR@30.25-31.2" \
  --credit "SCP-023 by Pig_catapult - SCP Wiki - CC BY-SA 3.0|Gojo model by risqi26@27.7"
rm -f "$LIM"
