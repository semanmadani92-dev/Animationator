#!/bin/bash
# Final cut of Gojo vs SCP-3008:  bash gojo_vs_3008_finish.sh FRAMES_DIR SFX.wav OUT.mp4
# Cold open = all their hands stop on Infinity (frames 360-380), then captions and credits. Caption times = 0.7 s + frame / 30.
set -e
F=$(realpath "$1"); SFX=$(realpath "$2"); OUT=$(realpath -m "$3")
cd "$(dirname "$0")"
LIM="${OUT%.mp4}_lim.wav"; ffmpeg -v error -y -i "$SFX" -af "aresample=192000,alimiter=limit=0.7:attack=1:release=60:level=false,aresample=48000" "$LIM"
python3 edit.py "$F" g3008 "$LIM" "$OUT" --cold 360-380 \
  --text "GOJO vs SCP-3008@0.0-1.9" --text "“THIS STORE NEVER ENDS?|NEITHER DO I.”@2.0-4.1" --text "LIGHTS ON =|THEY IGNORE YOU@4.3-5.9" --text "THE STAFF|HAVE NO FACES@6.0-7.3" \
  --text "LIGHTS OUT.@7.4-8.1" --text "“THE STORE IS NOW CLOSED.|PLEASE EXIT THE BUILDING.”@8.2-11.3" --text "“RELAX.|I'M JUST BROWSING.”@11.6-13.2" \
  --text "INFINITY@13.4-14.3" --text "TOO TALL@14.3-15.3" --text "TOO SHORT@16.5-17.3" --text "“CLEAN-UP|ON AISLE THREE.”@17.4-18.5" --text "THE DEAD ONES|ATTRACT MORE@18.7-19.7" \
  --text "“EVERYONE,|COME CLOSER.”@19.8-20.9" --text "BLUE PULLS@21.0-22.2" --text "“HOLLOW...|PURPLE.”@22.5-24.1" --text "NO BACK WALL.|IT NEVER ENDS.@25.2-26.4" \
  --text "“OH. THERE'S|THE EXIT.”@26.9-28.5" --text "THE EXITS MOVE.@29.0-30.1" --text "“THE STORE IS NOW CLOSED.”@30.7-32.2" --text "“OKAY. THIS MIGHT|TAKE A WHILE.”@32.25-34.7" \
  --credit "SCP-3008 by Mortos - SCP Wiki - CC BY-SA 3.0|Gojo model by risqi26@30.3"
rm -f "$LIM"
