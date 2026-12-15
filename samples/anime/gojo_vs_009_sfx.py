"""Soundtrack for gojo_vs_009.py, built from the beats.json it writes.   python gojo_vs_009_sfx.py BEATS.json OUT.wav VO_DIR [SFX_DIR]
Ice crackle and snaps as the red front races through the water, a glassy shimmer where it stops on Infinity, Red's
blast and the runaway freeze, the sprinkler hiss, rain ticks on the shell, Hollow Purple's whirr and erasure, an alarm
under it all, and Gojo's four lines (designed voice, not anyone's real voice). Recorded CC0 sounds from OpenGameArt
("100 CC0 SFX", "13 swishes") plus synthesised layers. Loudness-normalised to -16 LUFS, peaks under -1.5 dBTP."""
import json, os, subprocess, sys
import numpy as np
import soundfile as sf
import librosa
import sfxlib as X
from sfxlib import sec

B = json.load(open(sys.argv[1])); OUT = sys.argv[2]; VO = sys.argv[3]
SFX = sys.argv[4] if len(sys.argv) > 4 else "/home/user/sfx_cc0"
END = B["end"]
X.init(sec(END + 1), seed=9)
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
    if s >= X.N or s < 0: return
    x = np.zeros(X.N); n = min(len(y), X.N - s); x[s:s + n] = y[:n]
    X.add(x, gain, pan)


swish = lambda f, k, g=0.2, p=0.0, rate=1.0: put(f"swish/swishes/swish-{k}.wav", f, g, p, rate)
step = lambda f, g=0.08, p=0.0: put(f"sfx100/wooden_0{1 + int(f) % 3}.ogg", f, g, p, 1.0, 9)
tick = lambda f, g=0.05, p=0.0: put(f"sfx100/glass_0{1 + int(f) % 5}.ogg", f, g, p, 1.6, 0)     # ice snapping into place


def ripple(f, g=0.06):
    e = X.env(sec(f) - 0.02, sec(f) + 0.05, sec(f) + 0.5, sec(f) + 0.9)
    X.add(X.band(X.noise(), 3500, 9000) * e * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * t)), g)


def orb_hum(f0, f1, hz, g=0.03):
    e = X.env(sec(f0), sec(f0) + 0.2, sec(f1) - 0.1, sec(f1))
    X.add(X.stereo(X.osc(hz + 30 * np.sin(2 * np.pi * 0.7 * t)) * e, 400), g)


def boom(f, g=0.35, hz=48):
    X.add(np.sin(2 * np.pi * hz * np.maximum(t - sec(f), 0)) * X.decay(sec(f), 0.7, 0.01), g)


# ---- bed: cold room tone, a slow alarm (two-tone, far away), ducked under the lines
X.add(X.stereo(X.band(X.noise(), 40, 300), 700), 0.02)
alarm = np.sin(2 * np.pi * np.where((t % 1.6) < 0.8, 660, 520) * t) * X.env(0.2, 0.6, sec(B["hp"][5]) + 0.5, sec(B["hp"][5]) + 1.5)
X.add(X.stereo(X.band(alarm, 300, 2000), 2500), 0.012)
# ---- the red front racing through the water: crackle that follows it, ice snaps as spikes are born
c0, c1 = B["creep"]
X.add(X.crackle(np.interp(t, [sec(c0), sec(c0) + 0.4, sec(c1) - 0.3, sec(c1) + 0.3], [0, 90, 140, 0]), 2500) * 1.0, 0.18)
for k, f in enumerate(B["spikes"]):
    if k % 3 == 0 and f <= END: tick(f, 0.035 + 0.02 * (k % 2), 0.4 * np.sin(k))
ripple(B["stop"], 0.07)
for f in range(B["steps_in"][0] + 8, B["steps_in"][1], 15): step(f, 0.08, -0.3)
# ---- Red: hum at the hand, release, the hit... and the runaway freeze (deep crunch, glass bursting out)
r_orb, shoot_r, rhit = B["red"]
orb_hum(r_orb, shoot_r + 3, 180, 0.03); swish(shoot_r + 2, 11, 0.22, -0.2, 0.8)
put("sfx100/explosion.ogg", rhit, 0.4, 0.3); boom(rhit, 0.28)
e0, e1 = B["erupt"]
for k in range(10): put(f"sfx100/glass_0{1 + k % 5}.ogg", e0 + 2 + k * 3, 0.16 - 0.01 * k, 0.6 * np.sin(k * 1.7), 0.7 + 0.05 * k)
X.add(X.crackle(np.interp(t, [sec(e0), sec(e0) + 0.2, sec(e1), sec(e1) + 0.6], [0, 400, 120, 0]), 1200), 0.22)
ripple(e0 + 18, 0.06)
# ---- sprinklers: a click, then a steady hiss; drops tick on the shell; the ice grows with the rain
s0, s1 = B["sprink"]
put("sfx100/switch_01.ogg", s0 - 3, 0.12, 0.2)
X.add(X.stereo(X.band(X.noise(), 2000, 9000) * X.env(sec(s0), sec(s0) + 0.4, sec(s1), sec(s1) + 0.7), 1200), 0.035)
d0, d1 = B["dome"]
X.add(X.crackle(np.interp(t, [sec(d0), sec(d0) + 0.5, sec(d1), sec(d1) + 0.4], [0, 25, 25, 0]), 4000), 0.1)
g0, g1 = B["grow"]
X.add(X.crackle(np.interp(t, [sec(g0), sec(g0) + 0.5, sec(g1), sec(g1) + 0.5], [0, 60, 60, 0]), 1500), 0.12)
# ---- the shell turns red: a rising glassy shimmer, drop by drop
v0, v1 = B["conv"]
X.add(X.band(X.noise(), 3000, 8000) * X.env(sec(v0), sec(v1) - 0.3, sec(v1), sec(v1) + 0.6) * (0.6 + 0.4 * np.sin(2 * np.pi * 17 * t)), 0.05)
for k, f in enumerate(range(v0, v1, 4)): tick(f, 0.03, 0.5 * np.sin(k))
ripple(v0 + 6, 0.06)
# ---- Hollow Purple: whirr speeding up, release, erasure (a deep boom and a hollow suck, then nothing)
hb, hr, hs, hm, sp, la = B["hp"]
f = hb + 4.0
while f < la:
    u = (f - hb) / (la - hb); swish(f, 1 + int(f) % 13, 0.03 + 0.08 * u, 0.0, 1.2); f += 5 - 2.8 * u
orb_hum(hb, la, 110, 0.025); orb_hum(hr, la, 165, 0.02)
swish(la - 1, 9, 0.3, 0.0, 0.7)
er = min(B["erase"]) if B["erase"] else la + 8
put("sfx100/explosion.ogg", er + 2, 0.5); boom(er + 2, 0.35, 42)
X.add(X.band(X.noise(), 100, 900) * X.env(sec(er), sec(er) + 0.1, sec(er) + 0.6, sec(er) + 1.6), 0.06)
# ---- after: the rain stops, drips; he walks off
for k in range(8): put(f"sfx100/plop_0{1 + k % 2}.ogg", s1 + 10 + k * 11, 0.05, 0.5 * np.sin(k), 1.2)
for f in range(B["steps_out"][0] + 6, B["steps_out"][1], 15): step(f, 0.08, 0.2)
# ---- Gojo's lines (a gap under each: the bed is quiet there)
for ln in B["lines"]:
    put(os.path.join(VO, ln["file"]), ln["frame"], 0.55, 0.0)

mix = X.BUS / max(1.0, np.abs(X.BUS).max() / 0.9)
mix *= 1 - X.smooth((t - (t[-1] - 0.6)) / 0.6)
tmp = OUT + ".raw.wav"
sf.write(tmp, mix.T.astype(np.float32), X.SR)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", str(X.SR), OUT], check=True)
os.remove(tmp)
print("wrote", OUT)
