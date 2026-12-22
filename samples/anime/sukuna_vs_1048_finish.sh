#!/bin/bash
# Final cut of Sukuna vs SCP-1048:  bash sukuna_vs_1048_finish.sh FRAMES_DIR SFX.wav OUT.mp4
# Cold open = he cuts the ears off himself (frames 404-424), then captions and credits. Caption times = 0.7 s + frame / 30.
set -e
F=$(realpath "$1"); SFX=$(realpath "$2"); OUT=$(realpath -m "$3")
cd "$(dirname "$0")"
# keep the true peak under about -2 dBTP after the AAC encode
LIM="${OUT%.mp4}_lim.wav"; ffmpeg -v error -y -i "$SFX" -af "aresample=192000,alimiter=limit=0.6:attack=1:release=60:level=false,aresample=48000" "$LIM"
python3 edit.py "$F" s1048 "$LIM" "$OUT" --cold 404-424 \
  --text "SUKUNA vs SCP-1048@0.7-2.4" --text "IT JUST WANTS|A HUG@2.6-3.8" --text "“WHAT IS THIS?|A TOY?”@4.0-6.4" \
  --text "IT BUILT A FRIEND@7.6-9.0" --text "MADE OF|HUMAN EARS@9.1-10.2" --text "ITS SCREAM|GROWS EARS@10.4-11.9" \
  --text "“EARS?|HOW DISGUSTING.”@12.0-14.1" --text "SCP-1048-C:|SCRAP METAL@14.9-16.2" \
  --text "“MY TURN.”@19.7-20.5" --text "DISMANTLE@20.6-21.9" --text "...WHY IS IT|WAVING?@22.5-23.8" \
  --text "“WAIT...”@25.8-27.2" --text "“WHERE IS MY EAR?”@27.5-28.9" \
  --text "IT'S BUILDING|A NEW ONE@29.0-30.0" --text "HOW MANY MORE|ARE OUT THERE?@30.2-32" \
  --credit "SCP-1048 by trennerdios - SCP Wiki - CC BY-SA 3.0|Sukuna (Yuji) model by risqi26@28.7"
rm -f "$LIM"
