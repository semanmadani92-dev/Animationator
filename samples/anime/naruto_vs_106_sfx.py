"""Soundtrack for naruto_vs_106.py (timings mirror it).   python naruto_vs_106_sfx.py OUT.wav [SFX_DIR]
Built from recorded CC0 sounds (OpenGameArt: "37 hits/punches", "13 swishes", "100 CC0 SFX", "80 CC0 creature SFX"),
placed on the exact contact frames, over a soft taiko-and-pad bed. Mixed quiet: loudness-normalised to about -16 LUFS
with peaks under -1.5 dBTP (ffmpeg loudnorm), no clipping, no distortion."""
import os, subprocess, sys
import numpy as np
import soundfile as sf
import librosa
import sfxlib as X
from sfxlib import sec

OUT = sys.argv[1]
SFX = sys.argv[2] if len(sys.argv) > 2 else "/home/user/sfx_cc0"
# ---- timings (frames, 30 fps): same as naruto_vs_106.py
RISE0, RISE1, DASH0, DASH1 = 10, 60, 62, 81
J1, C1, J2, C2 = 78, 92, 108, 121
HIT1, HIT2, HIT3, HIT4 = J1 + 5, C1 + 7, J2 + 5, C2 + 7
SC0 = 140; HIT5 = SC0 + 14
ROT0, ROT1, SINK0, SINK1, CREEP0, CREEP1, GRAB0, GRAB, POOF, REVEAL = 166, 228, 228, 262, 250, 292, 290, 318, 340, 352
RISE2A, RISE2B, RAS0, THROW = 360, 395, 400, 500
RELEASE = THROW + 2; IMPACT = RELEASE + 8
MELT0, MELT1, CPOOF, WALK0, WALK1, RISE3A, RISE3B, LOOK, RUN, END = 532, 572, 600, 578, 616, 680, 750, 732, 760, 915
COLD = 20                          # edit.py puts a 21-frame cold open in front; the bed is laid on the main timeline only

X.init(sec(END + 1), seed=106)
t = X.t
_c = {}


def smp(name, rate=1.0, lp=0):
    """a sample, mono, at the bus rate, peak 1. rate < 1 plays it lower and slower; lp = gentle low-pass taps"""
    k = (name, rate, lp)
    if k not in _c:
        y, sr = sf.read(os.path.join(SFX, name)); y = y if y.ndim == 1 else y.mean(1)
        y = librosa.resample(y, orig_sr=sr, target_sr=int(X.SR / rate))
        if lp: y = np.convolve(y, np.hanning(lp) / np.hanning(lp).sum(), "same")
        _c[k] = y / (np.abs(y).max() + 1e-9)
    return _c[k]


def put(name, f, gain, pan=0.0, rate=1.0, lp=0):
    y = smp(name, rate, lp); s = int(sec(f) * X.SR)
    if s >= X.N: return
    x = np.zeros(X.N); n = min(len(y), X.N - s); x[s:s + n] = y[:n]
    X.add(x, gain, pan)


hit_ids = iter([3, 7, 12, 18, 22, 26, 30, 9, 15, 33])
punch = lambda f, g=0.5, p=0.0: put(f"hits/hits/hit{next(hit_ids):02d}.mp3.flac", f, g, p)
swish = lambda f, k, g=0.22, p=0.0, rate=1.0: put(f"swish/swishes/swish-{k}.wav", f, g, p, rate)
step = lambda f, g=0.12, p=0.0: put(f"sfx100/wooden_0{1 + int(f) % 3}.ogg", f, g, p, 1.0, 9)
goo = lambda f, g=0.3, rate=0.7: put(f"creature/burble_0{1 + int(f) % 2}.ogg", f, g, 0.0, rate, 7)
growl = lambda f, k, g=0.25, rate=0.6: put(f"creature/monster_0{k}.ogg", f, g, 0.1, rate, 9)

# ---- the bed: soft taiko pulse + a low pad, ducked under the big moments
pad = sum(np.sin(2 * np.pi * f * t + k) for k, f in enumerate((55, 82.4, 110, 164.8))) / 4
pad *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * t)
bed = X.env(0, 1.5, sec(END) - 1.2, sec(END))
X.add(X.stereo(pad * bed, 600), 0.06)
tempo = 0.48                         # seconds per beat
for k, b in enumerate(np.arange(sec(DASH0), sec(END) - 0.5, tempo)):
    if sec(SINK0) < b < sec(POOF) and k % 2: continue                # sparse while he hides
    if sec(IMPACT) - 0.3 < b < sec(IMPACT) + 1.2: continue          # silence for the impact
    put("sfx100/wooden_02.ogg", b * X.FPS, 0.09 if k % 4 else 0.14, 0.0, 0.45, 25)

# ---- 0-60: the puddle spreads, he rises (wet, slow)
goo(4, 0.35); goo(26, 0.3, 0.6); goo(48, 0.25); growl(40, 3, 0.22)
# ---- the dash and the combo
for f in range(DASH0 + 2, DASH1, 4): step(f, 0.12, -0.2)
for f, k, side in ((HIT1, 3, -0.1), (HIT2, 7, 0.0), (HIT3, 4, -0.1), (HIT4, 9, 0.05)):
    swish(f - 4, k, 0.18)
    punch(f, 0.55 if f != HIT4 else 0.7, side)
    goo(f + 1, 0.12, 0.9)                                           # wet body
growl(HIT4 + 6, 1, 0.22)
# ---- his claw: a heavy swipe, Naruto hit, slides back
swish(HIT5 - 6, 7, 0.22, 0.1, 0.8); punch(HIT5, 0.5, 0.1)
for f in range(HIT5 + 2, HIT5 + 12, 4): step(f, 0.07, -0.1)
# ---- rotting knuckles: a quiet fizz
fz = X.band(X.noise(), 2500, 7000) * X.env(sec(HIT5 + 6), sec(ROT0), sec(ROT1), sec(ROT1 + 20)) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * t))
X.add(fz, 0.025)
growl(ROT0 + 40, 3, 0.18, 0.5)
for f in range(ROT0 + 32, SINK0, 13): step(f, 0.06, 0.2)
# ---- he sinks; Naruto creeps; out of the floor behind him
goo(SINK0, 0.35, 0.6); goo(SINK0 + 18, 0.25, 0.5)
for f in range(CREEP0 + 4, CREEP1, 11): step(f, 0.06)
put("creature/breath.ogg", GRAB0 + 4, 0.35, 0.2, 0.7, 5); goo(GRAB0, 0.35, 0.6)
punch(GRAB, 0.3); goo(GRAB + 6, 0.3, 0.55)
# ---- POOF: substitution, the real Naruto, his clone
for f, p in ((POOF, 0.2), (REVEAL - 2, -0.5)):
    X.add(X.band(X.noise(), 300, 3500) * X.decay(sec(f), 0.14, 0.004), 0.12, p)
    swish(f, 11, 0.12, p, 0.7)
# ---- he rises again and walks in
goo(RISE2A, 0.3, 0.6); growl(RISE2B - 10, 1, 0.2)
for f in range(RISE2B + 6, THROW, 16): step(f, 0.07, 0.3)
# ---- the Rasenshuriken: real whooshes spun into a whirr that speeds up and gets louder
f = RAS0 + 10.0
while f < IMPACT:
    u = (f - RAS0) / (IMPACT - RAS0)
    swish(f, 1 + int(f) % 13, 0.04 + 0.1 * u, -0.3 + 0.3 * u, 1.3)
    f += 4.5 - 2.5 * u
ring = X.osc(440 + 220 * X.smooth((t - sec(RAS0)) / sec(IMPACT - RAS0))) * X.env(sec(RAS0 + 10), sec(RAS0 + 40), sec(IMPACT) - 0.05, sec(IMPACT))
X.add(X.stereo(ring, 500), 0.012)
swish(RELEASE - 1, 9, 0.3, 0.0, 0.8)
# ---- impact: an explosion, a heavy hit, a soft low boom (no distortion)
put("sfx100/explosion.ogg", IMPACT, 0.6); punch(IMPACT, 0.5)
boom = np.sin(2 * np.pi * 50 * np.maximum(t - sec(IMPACT), 0)) * X.decay(sec(IMPACT), 0.7, 0.01)
X.add(boom, 0.35)
growl(IMPACT + 3, 3, 0.25, 0.75)
# ---- he melts
goo(MELT0, 0.35, 0.55); goo(MELT0 + 22, 0.3, 0.5); put("sfx100/splash_01.ogg", MELT0 + 30, 0.18, 0.0, 0.6, 15)
# ---- Naruto walks up, thumbs up
for f in range(WALK0 + 4, WALK1, 15): step(f, 0.08)
# ---- the puddle behind him; he rises; Naruto runs
goo(RISE3A - 16, 0.3, 0.55); goo(RISE3A + 20, 0.3, 0.5)
put("creature/breath.ogg", RISE3B - 22, 0.4, -0.2, 0.65, 5)
growl(LOOK + 4, 1, 0.3, 0.55)
for f in range(RUN + 2, RUN + 60, 4): step(f, 0.12, 0.4 * (f - RUN) / 60)
for f in range(RUN + 10, END, 16): step(f, 0.06, -0.1)
growl(END - 50, 3, 0.25, 0.5)

# ---- save without the old limiter: plain sum, then ffmpeg loudness normalisation
mix = X.BUS / max(1.0, np.abs(X.BUS).max() / 0.9)
mix *= 1 - X.smooth((t - (t[-1] - 0.6)) / 0.6)
tmp = OUT + ".raw.wav"
sf.write(tmp, mix.T.astype(np.float32), X.SR)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", str(X.SR), OUT], check=True)
os.remove(tmp)
print("wrote", OUT)
