#!/bin/bash
# Final cut of Goku vs SCP-457:  bash goku_vs_457_finish.sh FRAMES_DIR SFX.wav OUT.mp4
# 1) warm-grade + slow push-in on the tiny-flame shot (frames 742-777, which render pale on grey snow)
# 2) cold open from the split, captions, credits
set -e
F=$(realpath "$1"); SFX=$2; OUT=$3; E=$F.edit
mkdir -p "$E"; for p in "$F"/g457_*.png; do ln -sf "$p" "$E/"; done
python3 - "$F" "$E" <<'PY'
import sys, os, numpy as np
from PIL import Image
F, E = sys.argv[1:3]
for f in range(742, 778):
    im = np.asarray(Image.open(f"{F}/g457_{f:04d}.png").convert("RGB")).astype(float) / 255
    L = im.mean(2, keepdims=True); m = np.clip((L - .62) / .3, 0, 1); core = np.clip((L - .86) / .1, 0, 1)
    col = np.array([1, .45, .08]) * np.clip(L * 1.25, 0, 1) * (1 - core) + np.array([1, .9, .6]) * core
    o = Image.fromarray((np.clip((im * (1 - m * .85) + m * .85 * col) * .94, 0, 1) * 255).astype("uint8"))
    W, H = o.size; z = 1 + .18 * (f - 742) / 35; w, h = int(W / z), int(H / z)
    o = o.crop(((W - w) // 2, (H - h) // 2, (W - w) // 2 + w, (H - h) // 2 + h)).resize((W, H), Image.LANCZOS)
    q = f"{E}/g457_{f:04d}.png"; os.remove(q); o.convert("RGBA").save(q)   # same pixel format as the rest
PY
cd "$(dirname "$0")"
python3 edit.py "$E" g457 "$SFX" "$OUT" --cold 396-416 \
  --text "GOKU vs THE BURNING MAN@0.7-3.3" --text "EVERY HIT MAKES|IT BIGGER@3.6-7.0" --text "THE KAMEHAMEHA|JUST FED IT@11.2-13.8" \
  --text "NOW THERE ARE TWO@14.0-16.8" --text "PLAN B@19.2-21.4" --text "IT'S OVER...|RIGHT?@24.2-26.6" \
  --credit "SCP-457 - SCP Wiki - CC BY-SA 3.0|Goku model by Kari - CC-BY-4.0@30.2"
