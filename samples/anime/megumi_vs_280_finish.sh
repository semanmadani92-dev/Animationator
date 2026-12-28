#!/bin/bash
# Final cut of Megumi vs SCP-280:  bash megumi_vs_280_finish.sh FRAMES_DIR SFX.wav OUT.mp4
# Cold open = the white eyes, close up (frames 492-512), then captions and credits. Caption times = 0.7 s + frame / 30.
set -e
F=$(realpath "$1"); SFX=$(realpath "$2"); OUT=$(realpath -m "$3")
cd "$(dirname "$0")"
LIM="${OUT%.mp4}_lim.wav"; ffmpeg -v error -y -i "$SFX" -af "aresample=192000,alimiter=limit=0.7:attack=1:release=60:level=false,aresample=48000" "$LIM"
python3 edit.py "$F" m280 "$LIM" "$OUT" --cold 492-512 \
  --text "MEGUMI vs SCP-280@0.0-0.95" --text "“A LIVING SHADOW?|SHADOWS ARE MY THING.”@1.0-3.9" \
  --text "HIS HITS GO|RIGHT THROUGH IT@4.0-5.5" --text "IT GOES|THROUGH HIM@5.7-7.0" --text "IT STOPS|14 CM AWAY...@7.6-8.6" --text "THEN IT TEARS@8.7-9.6" \
  --text "“SO YOU TURN SOLID|WHEN YOU GRAB.”@9.9-12.0" --text "ITS HANDS|RIP STEEL@13.3-14.5" --text "“NUE!”@14.8-15.8" \
  --text "LIGHT PUSHES|IT BACK@16.3-17.0" --text "THE EYES ARE FAKE.|IT'S RETREATING@17.1-18.5" --text "TOO BRIGHT =|IT TELEPORTS@18.9-20.2" --text "BEHIND HIM.@20.5-21.7" \
  --text "“GOT YOU.”@22.6-23.5" --text "THE LAMP BLEW@24.3-25.0" --text "NO MORE LIGHT@25.1-26.0" --text "“WHITE EYES.|IT'S RUNNING AWAY.”@26.3-28.7" \
  --text "“WAIT.”@29.4-30.0" --text "NO EYES =|IT'S HUNTING@30.1-31.6" \
  --credit "SCP-280 by Dr Gears - SCP Wiki - CC BY-SA 3.0|Megumi model by risqi26@28.9"
rm -f "$LIM"
