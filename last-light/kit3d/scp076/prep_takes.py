"""Copy takes/<id>_wK.wav to <id>_wK.wav (silence trimmed). Able's lines (ids ending in 'm') get a short stone-room
reflection (he speaks from the doorway of the cube). Usage (from the kit3d dir): python scp076/prep_takes.py"""
import glob, os
import librosa
import numpy as np
import soundfile as sf

SR = 24000
D = os.path.dirname(os.path.abspath(__file__))


def stone_fx(y):
    n = int(.25 * SR)
    ir = np.exp(-np.arange(n) / (.06 * SR)) * np.random.default_rng(76).normal(0, 1, n)
    wet = np.convolve(y, ir)[:len(y)]; wet /= np.abs(wet).max() + 1e-9
    z = y / (np.abs(y).max() + 1e-9) + .12 * wet
    return z / (np.abs(z).max() + 1e-9) * .9


for f in sorted(glob.glob(f"{D}/takes/*_w*.wav")):
    y, _ = librosa.load(f, sr=SR)
    y, _ = librosa.effects.trim(y, top_db=35)
    y = np.concatenate([np.zeros(int(.03 * SR)), y, np.zeros(int(.08 * SR))])
    name = os.path.basename(f)
    if name.split("_")[0].endswith("m"): y = stone_fx(y)
    sf.write(f"{D}/{name}", y.astype(np.float32), SR)
    print(name, f"{len(y) / SR:.2f}s")
