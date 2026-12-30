"""Copy takes/<id>_wK.wav to <id>_wK.wav (silence trimmed). Line 07 is the staff: the project voice pitched down, flat and doubled, like a dead store announcement.
Usage (from the kit3d dir): python scp3008/prep_takes.py"""
import glob, os
import librosa
import numpy as np
import soundfile as sf

SR = 24000
D = os.path.dirname(os.path.abspath(__file__))
for f in sorted(glob.glob(f"{D}/takes/*_w*.wav")):
    y, _ = librosa.load(f, sr=SR)
    y, _ = librosa.effects.trim(y, top_db=35)
    if os.path.basename(f).startswith("07"):
        a, b, c = (librosa.effects.pitch_shift(y, sr=SR, n_steps=n) for n in (-4, -6.5, -3))
        out = np.zeros(len(y) + int(.35 * SR))
        for v, d, g in ((a, 0, 1.0), (b, .018, .55), (c, .045, .35), (a, .16, .2), (b, .3, .12)):
            i = int(d * SR); out[i:i + len(v)] += v * g
        y = out
    y = np.concatenate([np.zeros(int(.03 * SR)), y, np.zeros(int(.08 * SR))])
    sf.write(f"{D}/{os.path.basename(f)}", (y / max(1, np.abs(y).max())).astype(np.float32), SR)
    print(os.path.basename(f), f"{len(y) / SR:.2f}s")
