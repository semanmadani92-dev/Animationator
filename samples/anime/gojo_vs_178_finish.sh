#!/bin/bash
# Final cut of Gojo vs SCP-178:  bash gojo_vs_178_finish.sh FRAMES_DIR SFX.wav OUT.mp4
# Cold open = the claws go through the table (frames 432-452), then captions and credits. Caption times = 0.7 s + frame / 30.
set -e
F=$(realpath "$1"); SFX=$(realpath "$2"); OUT=$(realpath -m "$3")
cd "$(dirname "$0")"
LIM="${OUT%.mp4}_lim.wav"; ffmpeg -v error -y -i "$SFX" -af "aresample=192000,alimiter=limit=0.7:attack=1:release=60:level=false,aresample=48000" "$LIM"
python3 edit.py "$F" g178 "$LIM" "$OUT" --cold 432-452 \
  --text "GOJO vs SCP-178@0.7-2.1" --text "“3D GLASSES?|I DON'T NEED THOSE.”@2.2-4.6" --text "SIX EYES@4.8-6.2" \
  --text "THEY'RE JUST|CURIOUS...@6.4-7.7" --text "“PERSONAL SPACE,|BIG GUY.”@7.8-9.5" --text "ONE RULE:|DON'T TOUCH THEM@9.6-10.5" \
  --text "HE TOUCHED IT.@10.7-11.7" --text "ALWAYS THREE CLAWS@12.0-13.6" --text "AND THEY|DON'T STOP@13.9-15.7" --text "“THREE CLAWS.|ZERO HITS.”@15.9-18.0" \
  --text "“BLUE PULLS|YOU IN.”@20.6-22.6" --text "“RED PUSHES.”@23.1-24.4" --text "GONE?@26.2-27.4" \
  --text "GLASSES ON.@28.1-29.2" --text "“THEY'RE NOT LOOKING|AT ME ANYMORE.”@29.3-31.3" \
  --credit "SCP-178 by 91stCataclysm - SCP Wiki - CC BY-SA 3.0|Gojo model by risqi26@28.7"
rm -f "$LIM"
