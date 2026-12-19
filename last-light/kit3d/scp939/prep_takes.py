"""Copy takes/<id>_wK.wav to <id>_wK.wav (silence trimmed). The creature's lines (ids ending in 'm') get a mimic effect:
the voice is almost right but not quite: a second copy a little lower and late (two throats), a wet low-pass, and for 05m
distance (it calls from far down the dark corridor). Usage (from the kit3d dir): python scp939/prep_takes.py"""
import glob, os
import librosa
import numpy as np
import soundfile as sf

SR = 24000
D = os.path.dirname(os.path.abspath(__file__))


def mimic(y, far):
    lo = librosa.effects.pitch_shift(y, sr=SR, n_steps=-2.5)
    d = int(.018 * SR); lo = np.concatenate([np.zeros(d), lo])[:len(y)]
    z = .75 * y + .55 * lo
    k = 9 if far else 4                                        # muffle (far away = more)
    z = np.convolve(z, np.hanning(k) / np.hanning(k).sum(), "same")
    ir = np.exp(-np.arange(int((.5 if far else .18) * SR)) / (.12 * SR)) * np.random.default_rng(939).normal(0, 1, int((.5 if far else .18) * SR))
    wet = np.convolve(z, ir)[:len(z)]; wet /= np.abs(wet).max() + 1e-9
    z = z / (np.abs(z).max() + 1e-9) + (.35 if far else .12) * wet
    return z / (np.abs(z).max() + 1e-9) * .9


for f in sorted(glob.glob(f"{D}/takes/*_w*.wav")):
    y, _ = librosa.load(f, sr=SR)
    y, _ = librosa.effects.trim(y, top_db=35)
    y = np.concatenate([np.zeros(int(.03 * SR)), y, np.zeros(int(.08 * SR))])
    name = os.path.basename(f)
    if name.split("_")[0].endswith("m"): y = mimic(y, far=name.startswith("05m"))
    sf.write(f"{D}/{name}", y.astype(np.float32), SR)
    print(name, f"{len(y) / SR:.2f}s")
