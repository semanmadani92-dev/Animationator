"""Copy takes/<id>_wK.wav to <id>_wK.wav (silence trimmed). The mask's lines (ids ending in 'm') get a subtle effect:
a faint second voice a little lower and late, as if something else speaks along with it, and a short hard-room
reflection (behind porcelain). Usage (from the kit3d dir): python scp035/prep_takes.py"""
import glob, os
import librosa
import numpy as np
import soundfile as sf

SR = 24000
D = os.path.dirname(os.path.abspath(__file__))


def mask_fx(y):
    lo = librosa.effects.pitch_shift(y, sr=SR, n_steps=-3)
    d = int(.025 * SR); lo = np.concatenate([np.zeros(d), lo])[:len(y)]
    z = y + .28 * lo
    n = int(.12 * SR)
    ir = np.exp(-np.arange(n) / (.035 * SR)) * np.random.default_rng(35).normal(0, 1, n)
    wet = np.convolve(z, ir)[:len(z)]; wet /= np.abs(wet).max() + 1e-9
    z = z / (np.abs(z).max() + 1e-9) + .1 * wet
    return z / (np.abs(z).max() + 1e-9) * .9


for f in sorted(glob.glob(f"{D}/takes/*_w*.wav")):
    y, _ = librosa.load(f, sr=SR)
    y, _ = librosa.effects.trim(y, top_db=35)
    y = np.concatenate([np.zeros(int(.03 * SR)), y, np.zeros(int(.08 * SR))])
    name = os.path.basename(f)
    if name.split("_")[0].endswith("m"): y = mask_fx(y)
    sf.write(f"{D}/{name}", y.astype(np.float32), SR)
    print(name, f"{len(y) / SR:.2f}s")
