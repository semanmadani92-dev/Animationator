"""Soundtrack for sukuna_vs_035.py (timings mirror it).   python sukuna_vs_035_sfx.py OUT.wav VO_DIR [SFX_DIR]
VO_DIR holds the mask's lines (m1, m2a, m2b, m3, m4 .wav): a designed voice (not anyone's real voice), the same one as the
SCP-035 D-class episode. Recorded CC0 sounds (OpenGameArt: "37 hits/punches", "13 swishes", "100 CC0 SFX",
"80 CC0 creature SFX") on the exact contact frames, over a low pulse bed. Mixed quiet: loudness-normalised to about
-16 LUFS with peaks under -1.5 dBTP (ffmpeg alimiter on the punch transients, then loudnorm)."""
import os, subprocess, sys
import numpy as np
import soundfile as sf
import librosa
import sfxlib as X
from sfxlib import sec

OUT, VO = sys.argv[1], sys.argv[2]
SFX = sys.argv[3] if len(sys.argv) > 3 else "/home/user/sfx_cc0"
# ---- timings (frames, 30 fps): same as sukuna_vs_035.py
J1, C1 = 88, 101; HIT1, HIT2 = J1 + 5, C1 + 7
SC0 = 122; HIT3 = SC0 + 14
M1A, D1S = 139, 204; D1 = [D1S + 2, D1S + 3, D1S + 5]
D2S = 246; D2 = [D2S + 2, D2S + 4, D2S + 6, D2S + 9, D2S + 12]
FLY = 3
M2A, HOOK0 = D2[-1] + FLY + 2, 318; HOOK = HOOK0 + 9; M2C = HOOK + 8
F_EN, F_ORB, F_ARROW, SHOOT_F = 346, 352, 372, 420
F_REL = SHOOT_F + 3; FHIT = F_REL + 7; DEATH = FHIT + 2
DET = DEATH + 20; MLAND = DET + 20
D3S = 556; D3 = [D3S + 2, D3S + 4]
M3A, SMILE0, SPREAD0, RISE0, RISE1, M4A, REACH, END = 582, 600, 620, 682, 760, 776, 812, 930
WALKS = [(0, J1 - 4), (116, SC0 + 2), (D1[-1] + FLY + 16, D2S - 2), (M2A + 17, HOOK0 - 2), (395, F_REL + 4)]

X.init(sec(END + 1), seed=35)
t = X.t
_c = {}


def smp(name, rate=1.0, lp=0):
    k = (name, rate, lp)
    if k not in _c:
        y, sr = sf.read(name if os.path.isabs(name) else os.path.join(SFX, name)); y = y if y.ndim == 1 else y.mean(1)
        y = librosa.resample(y, orig_sr=sr, target_sr=int(X.SR / rate))
        if lp: w = np.hanning(lp + 2); y = np.convolve(y, w / w.sum(), "same")
        _c[k] = y / (np.abs(y).max() + 1e-9)
    return _c[k]


def put(name, f, gain, pan=0.0, rate=1.0, lp=0):
    y = smp(name, rate, lp); s = int(sec(f) * X.SR)
    if s >= X.N: return
    x = np.zeros(X.N); n = min(len(y), X.N - s); x[s:s + n] = y[:n]
    X.add(x, gain, pan)


hit_ids = iter([5, 11, 17, 21, 27, 8, 14, 30, 2, 19])
punch = lambda f, g=0.5, p=0.0: put(f"hits/hits/hit{next(hit_ids):02d}.mp3.flac", f, g, p)
swish = lambda f, k, g=0.2, p=0.0, rate=1.0: put(f"swish/swishes/swish-{k}.wav", f, g, p, rate)
step = lambda f, g=0.08, p=0.0: put(f"sfx100/wooden_0{1 + int(f) % 3}.ogg", f, g, p, 1.1, 9)
drip = lambda f, g=0.05, p=0.0: put(f"sfx100/plop_0{1 + int(f) % 2}.ogg", f, g, p, 1.5, 4)
groan = lambda f, k, g=0.16, rate=0.55, p=0.2: put(f"creature/monster_0{k}.ogg", f, g, p, rate, 10)
hiss = lambda f, g=0.1, p=0.0: put("creature/spit_02.ogg", f, g, p, 1.4, 3)                   # sludge burning cloth and skin


def crackle(f0, f1, g=0.03):
    """fire: a band of crackling noise with random pops"""
    e = X.env(sec(f0), sec(f0) + 0.15, sec(f1) - 0.8, sec(f1))
    X.add(X.crackle(14, 900, 5000) * e, g)


def boom(f, g=0.35, hz=48):
    X.add(np.sin(2 * np.pi * hz * np.maximum(t - sec(f), 0)) * X.decay(sec(f), 0.7, 0.01), g)


def roar_flame(f0, f1, g=0.05):
    """the flame in his hand: a low rushing roar (filtered noise) that swells until the shot"""
    e = X.env(sec(f0), sec(f0) + 0.3, sec(f1) - 0.05, sec(f1)) * np.clip((t - sec(f0)) / max(0.1, sec(f1 - f0)), 0, 1)
    X.add(X.band(X.noise(), 120, 1400) * e, g)


# ---- the bed: a low pulse, ducked for the big moments
pad = sum(np.sin(2 * np.pi * f * t + k) for k, f in enumerate((46, 69, 92))) / 3
pad *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.08 * t)
X.add(X.stereo(pad * X.env(0, 1.5, sec(END) - 1.2, sec(END)), 600), 0.05)
for k, b in enumerate(np.arange(sec(J1 - 30), sec(END) - 0.5, 0.5)):
    if sec(FHIT) - 0.3 < b < sec(FHIT) + 1.6 or sec(M4A) - 0.3 < b < sec(M4A) + 1.4: continue
    put("sfx100/wooden_02.ogg", b * X.FPS, 0.07 if k % 4 else 0.12, 0.0, 0.45, 25)

# ---- it walks in, dripping
for a, b in WALKS:
    for f in range(a + 4, b, 13): step(f, 0.07, 0.25)
for f in range(6, FHIT - 10, 23): drip(f + 9, 0.05, 0.2)
groan(20, 4, 0.14)
# ---- jab, cross; its claw burns his chest
swish(HIT1 - 3, 7, 0.16, -0.1); punch(HIT1, 0.45)
swish(HIT2 - 4, 9, 0.18, -0.1); punch(HIT2, 0.5); groan(HIT2 + 2, 2, 0.12, 0.6)
swish(HIT3 - 4, 4, 0.2, 0.1, 0.8); punch(HIT3, 0.4, -0.2); hiss(HIT3 + 1, 0.12, -0.2); hiss(HIT3 + 25, 0.07, -0.2)
# ---- "Such a strong body... give it to me."
put(os.path.join(VO, "m1.wav"), M1A, 0.34, 0.15)
# ---- Dismantle: invisible blades, each a fast thin swish and a cut
for i, r in enumerate(D1 + D2):
    swish(r, 1 + (i * 5) % 13, 0.16, 0.2 * np.sin(i), 1.6)
    put("sfx100/metal_03.ogg", r + FLY, 0.05, 0.2, 1.9, 3)
    put(f"hits/hits/hit{(3 + i * 7) % 28 + 1:02d}.mp3.flac", r + FLY, 0.16, 0.2)
groan(D1[0] + FLY + 2, 3, 0.12, 0.6); groan(D2[3] + FLY + 2, 1, 0.12, 0.65)
# ---- "Cut me all you like." The hook. "This body is already dead."
put(os.path.join(VO, "m2a.wav"), M2A, 0.34, 0.15)
swish(HOOK - 4, 3, 0.22, 0.0, 0.8); punch(HOOK, 0.6); boom(HOOK, 0.12, 60)
put(os.path.join(VO, "m2b.wav"), M2C, 0.34, 0.15)
# ---- Fuga: the flame in his hand, drawn out into an arrow; fired; the body burns and falls
put("sfx100/explosion.ogg", F_ORB, 0.08, -0.2, 0.45, 20)                # ignition: a soft low whump
roar_flame(F_ORB, F_REL, 0.06)
swish(F_REL - 1, 11, 0.3, 0.1, 0.7)
put("sfx100/explosion.ogg", FHIT, 0.55, 0.2); boom(FHIT, 0.35, 42)
crackle(FHIT + 2, FHIT + 150, 0.035)
put("sfx100/slam_04.ogg", DEATH + 22, 0.18, 0.3, 0.75, 9)                 # the body hits the floor
# ---- the mask pops off: porcelain on concrete, rocking, still
put("sfx100/dishes_01.ogg", MLAND, 0.14, 0.1, 1.0, 2)
for k, d in enumerate((7, 12, 16, 19)): put("sfx100/dishes_03.ogg", MLAND + d, 0.05 / (1 + k), 0.1, 1.2, 2)
# ---- Dismantle at the mask: the blades ring off it
for i, r in enumerate(D3):
    swish(r, 6 + i, 0.18, 0.0, 1.6)
    put("sfx100/metal_05.ogg", r + FLY, 0.16, 0.1, 1.3, 0); put("sfx100/bell_02.ogg", r + FLY, 0.04, 0.1, 1.6, 0)
# ---- "You can't break me." It smiles. The sludge spreads, lifts it to his face.
put(os.path.join(VO, "m3.wav"), M3A, 0.36, 0.0)
for f in range(SPREAD0, RISE1, 11): drip(f, 0.04, 0.15 * np.sin(f))
put("creature/burble_01.ogg", SPREAD0 + 6, 0.07, 0.0, 0.6, 6); put("creature/burble_02.ogg", RISE0 + 4, 0.09, 0.0, 0.55, 6)
X.add(X.band(X.noise(), 60, 400) * X.env(sec(RISE0), sec(RISE0) + 0.6, sec(RISE1) - 0.3, sec(RISE1) + 0.3), 0.04)
# ---- "Put me on." His hand comes up. Silence, a sting.
put(os.path.join(VO, "m4.wav"), M4A, 0.4, 0.0)
put("creature/breath.ogg", REACH + 6, 0.08, 0.0, 0.8, 5)
boom(END - 24, 0.25, 40)

# ---- save: plain sum, a gentle peak limiter, then loudness normalisation
mix = X.BUS / max(1.0, np.abs(X.BUS).max() / 0.9)
mix *= 1 - X.smooth((t - (t[-1] - 0.6)) / 0.6)
tmp = OUT + ".raw.wav"
sf.write(tmp, mix.T.astype(np.float32), X.SR)
LIM, LN = "alimiter=limit=0.5:attack=2:release=60:level=false", "loudnorm=I=-16:TP=-1.5:LRA=11"
import json, re                                                          # two-pass loudnorm (linear: one gain for the whole mix)
err = subprocess.run(["ffmpeg", "-hide_banner", "-i", tmp, "-af", f"{LIM},{LN}:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
m = json.loads(re.search(r"\{[^{}]*\}\s*$", err).group(0))
ln2 = f"{LN}:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-af", f"{LIM},{ln2}", "-ar", str(X.SR), OUT], check=True)
os.remove(tmp)
print("wrote", OUT)
