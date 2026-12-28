"""Soundtrack for megumi_vs_280.py, built from the beats.json it writes.   python megumi_vs_280_sfx.py BEATS.json OUT.wav VO_DIR [SFX_DIR]
SCP-280 has no voice in the article, so it never growls: only air, smoke, and what its hands do (cloth, steel). Megumi's hits, Nue's wings
and lightning, the lamp, and near silence for the eyes. CC0 recordings (OpenGameArt) plus synthesised layers. -16 LUFS."""
import json, os, re, subprocess, sys
import numpy as np
import soundfile as sf
import librosa
import sfxlib as X
from sfxlib import sec

B = json.load(open(sys.argv[1])); OUT = sys.argv[2]; VO = sys.argv[3]
SFX = sys.argv[4] if len(sys.argv) > 4 else os.path.expanduser("~/sfx_cc0")
END = B["end"]; X.init(sec(END + 1), seed=280); t = X.t; _c = {}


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
    x = np.zeros(X.N); n = min(len(y), X.N - s); x[s:s + n] = y[:n]; X.add(x, gain, pan)


swish = lambda f, k, g=0.2, p=0.0, rate=1.0: put(f"swish/swishes/swish-{k}.wav", f, g, p, rate)
step = lambda f, g=0.08, p=0.0: put(f"sfx100/wooden_0{1 + int(f) % 3}.ogg", f, g, p, 1.0, 9)
punch = lambda f, k, g=0.5, p=0.0: put(f"hits/hits/hit{k:02d}.mp3.flac", f, g, p)


def boom(f, g=0.35, hz=48): X.add(np.sin(2 * np.pi * hz * np.maximum(t - sec(f), 0)) * X.decay(sec(f), 0.7, 0.01), g)
def ring(f, g, p, base=1500):                             # claws stopping on Infinity: three glassy tones, slightly apart
    for j, m in enumerate((1.0, 1.19, 1.42)): X.add(np.sin(2 * np.pi * base * m * t) * X.decay(sec(f) + .012 * j, .16, .001), g / 3, p)
    X.add(X.band(X.noise(), 3000, 9000) * X.decay(sec(f), .05, .001), g * .5, p)
def rip(f, g, p):                                         # three lines torn into the tiles
    for j in range(3): X.add(X.band(X.noise(), 500, 3200) * X.env(sec(f + j), sec(f + j) + .01, sec(f + j) + .06, sec(f + j) + .16), g, p)
def hum(a, b, hz, g):
    k = np.clip((t - sec(a)) / max(.1, sec(b - a)), 0, 1); X.add((np.sin(2 * np.pi * hz * t) + .5 * np.sin(2 * np.pi * hz * 1.5 * t)) * X.env(sec(a), sec(a) + .15, sec(b) - .03, sec(b) + .06) * (.4 + .6 * k), g)


def air(a, b, g, lo=60, hi=420, p=0.0): X.add(X.band(X.noise(), lo, hi) * X.env(sec(a), sec(a + (b - a) * .5), sec(a + (b - a) * .55), sec(b)), g, p)
def smoke(f, g=.12, p=0.0): X.add(X.band(X.noise(), 250, 2600) * X.decay(sec(f), .22, .03), g, p)
def zap(f, g=.12, p=0.0, d=.16):                          # an electric snap: buzz + crackle
    X.add(X.band(np.sign(np.sin(2 * np.pi * 118 * t)) * X.noise(), 900, 7000) * X.decay(sec(f), d, .002), g, p)
    X.add(X.crackle(np.where((t > sec(f)) & (t < sec(f) + d * 2), 500, 0), 1800), g * 1.6, p)
def flap(f, g=.12, p=0.0): swish(f, 3 + int(f) % 7, g, p, .5); X.add(X.band(X.noise(), 60, 500) * X.decay(sec(f), .12, .03), g * .6, p)

# ---- the hall: air, the lamp's hum (it dies with the lamp), a low pulse while it hunts
X.add(X.stereo(X.band(X.noise(), 40, 260), 700), .018); F = B["flash"]
X.add((np.sin(2 * np.pi * 100 * t) + .4 * np.sin(2 * np.pi * 200 * t)) * X.env(0, .3, sec(F) - .05, sec(F)), .006)
pad = sum(np.sin(2 * np.pi * f * t + k) for k, f in enumerate((43.7, 65.4, 87.3))) / 3
X.add(X.stereo(pad * X.env(0, 1.2, sec(F), sec(F) + .5), 600), .05); X.add(X.stereo(pad * X.env(sec(B["shut"]), sec(B["snap"]) - .3, sec(B["snap"]), sec(B["snap"]) + .05), 600), .09)
b = 1.0
while b < sec(F) - .4: put("sfx100/wooden_02.ogg", b * 30, .12, 0, .45, 25); b += .5
# ---- it drifts in, his hits go through smoke, it goes through him
air(20, 96, .05, p=.3)
for h in (B["p1"], B["p1"] + 9): swish(h - 3, 7, .2); smoke(h, .14, .1)
swish(B["p2"] - 4, 9, .26, 0, .85); smoke(B["p2"], .18, .1)
a, z = B["thru"]; air(a - 6, z + 10, .16, 90, 900); X.add(X.osc(np.interp(t, [sec(a), sec(z)], [190, 120])) * X.env(sec(a), sec(a) + .4, sec(z) - .3, sec(z) + .1), .03); put("sfx100/gong_02.ogg", a + 6, .07, 0, .45, 8)
swish(z + 2, 5, .1, -.1, .7)
st = B["stop"]; X.add(X.osc(np.interp(t, [sec(st), sec(B["grab"])], [520, 780])) * X.env(sec(st), sec(B["grab"]) - .1, sec(B["grab"]) - .05, sec(B["grab"])), .012)
for f in (st + 4, st + 12, st + 20): put("sfx100/wooden_01.ogg", f, .035, -.3, .7, 9)
# ---- solid: the grab, cloth straining, the kick
g = B["grab"]; swish(g - 4, 4, .2, 0, .7); punch(g, 14, .4); boom(g, .2, 55)
for f in range(g + 6, B["kick"] - 5, 7): X.add(X.band(X.noise(), 700, 3500) * X.decay(sec(f), .07, .02), .05, .1)
k = B["kick"]; swish(k - 4, 9, .24, 0, .85); punch(k, 11, .55, -.1); boom(k, .22, 58); smoke(k + 2, .12, -.3)
# ---- the lunge, the flip, the locker
w = B["sw"]; air(w - 28, w + 10, .09, 80, 700, -.2); swish(w - 14, 6, .16, .1, .7); step(w + 16, .16, .3); T, R = B["tear"], B["ripped"]
swish(T - 6, 4, .24, 0, .7); put("sfx100/slam_03.ogg", T, .32, 0, .9); boom(T, .2, 60); put("sfx100/metal_04.ogg", T + 1, .16, 0, .8)
X.add(X.band(X.noise(), 700, 5200) * X.env(sec(T) + .06, sec(T) + .2, sec(R) - .1, sec(R) + .08) * (.6 + .4 * np.sin(2 * np.pi * 23 * t)), .1)   # steel giving
X.add(X.osc(np.interp(t, [sec(T), sec(R)], [310, 190]), "saw") * X.env(sec(T) + .1, sec(T) + .25, sec(R) - .1, sec(R)), .018)
put("sfx100/metal_07.ogg", R, .12, .2, .9); put("sfx100/slam_04.ogg", R + 17, .26, .1, .8); put("sfx100/metal_02.ogg", R + 19, .1, -.2, .9)
# ---- Nue: the shadow opens, wings, lightning
n = B["rise"]; put("sfx100/splash_01.ogg", n - 8, .1, 0, .55, 9); boom(n, .22, 48); swish(n, 11, .24, 0, .6); put("creature/roar_03.ogg", n + 6, .06, .1, 1.9)
f = n + 6
while f < B["melt"]: flap(f, .1 if f < B["zap"] else .05, .2); f += 15
Z, G = B["zap"], B["big"]
for i, f in enumerate(range(Z, G - 4, 6)): zap(f, .1 if i else .22, (-.3, .2, -.1, .3)[i % 4])
boom(Z, .28, 50); X.add(X.osc(np.interp(t, [sec(Z), sec(G)], [90, 240]), "sq") * X.env(sec(Z), sec(Z) + .2, sec(G) - .02, sec(G)), .010)
X.add(X.band(X.noise(), 400, 6000) * X.env(sec(G) - .5, sec(G) - .03, sec(G), sec(G) + .05), .06); put("sfx100/explosion.ogg", G, .4, 0, .9); zap(G, .2, 0, .4); boom(G, .32, 42); smoke(G + 4, .14, -.3)
# ---- quiet; it forms again behind him; the hands; he turns and hits it
air(B["back"] - 6, B["grab2"] - 2, .1, 80, 800, .4); q = B["grab2"]; swish(q - 4, 4, .16, .2, .7); punch(q, 14, .32, .1); boom(q, .2, 45)
p = B["punch"]; swish(p - 4, 7, .24, 0, .9); punch(p, 17, .58, .1); boom(p, .24, 56); smoke(p + 2, .12, .3)
d = B["dive"]; X.add(X.band(X.noise(), 300, 3200) * X.env(sec(d) - .7, sec(d) - .05, sec(d), sec(d) + .04), .1, .2); punch(d, 27, .5, .2); boom(d, .28, 50)
for f in (d, d + 4, d + 8): zap(f, .16, .2)
put("sfx100/explosion.ogg", F, .5, .1, .8); zap(F, .24, .1, .5); boom(F, .36, 40); put("sfx100/glass_03.ogg", F + 2, .2, 0, 1.0); put("sfx100/glass_01.ogg", F + 16, .08, .1, 1.2)
m = B["melt"]; put("sfx100/splash_01.ogg", m, .09, .3, .5, 9); X.add(X.osc(np.interp(t, [sec(m), sec(m) + .6], [150, 60])) * X.env(sec(m), sec(m) + .1, sec(m) + .4, sec(m) + .6), .05)
# ---- the dark: eyes on, eyes off, fingers
e = B["eyes"]; put("sfx100/gong_02.ogg", e, .16, .2, .5, 5); boom(e, .14, 50); X.add(np.sin(2 * np.pi * 622 * t) * X.env(sec(e), sec(e) + .3, sec(B["shut"]) - .02, sec(B["shut"])), .006)
put("sfx100/switch_01.ogg", B["shut"], .14, .1, .7); b = sec(B["shut"]) + .35
while b < sec(B["snap"]): X.add(np.sin(2 * np.pi * 52 * t) * X.decay(b, .09, .01), .22); X.add(np.sin(2 * np.pi * 47 * t) * X.decay(b + .19, .09, .01), .15); b += .72
for j, f in enumerate(range(B["fing"] + 6, B["snap"] - 4, 6)): put("sfx100/wooden_01.ogg", f, .05, (-.5, .5)[j % 2], .75 + .05 * (j % 3), 8)
s_ = B["snap"]; X.add(X.band(X.noise(), 200, 2500) * X.env(sec(s_) - .7, sec(s_), sec(s_), sec(s_) + .02) ** 3, .1); punch(s_, 14, .4); boom(s_, .34, 40)
for ln in B["lines"]: put(os.path.join(VO, ln["file"]), ln["frame"], .6, 0.0)

mix = X.BUS / max(1.0, np.abs(X.BUS).max() / 0.9); mix *= 1 - X.smooth((t - (t[-1] - 0.12)) / 0.12)
tmp = OUT + ".raw.wav"; sf.write(tmp, mix.T.astype(np.float32), X.SR)
LIM, LN = "alimiter=limit=0.5:attack=2:release=60:level=false", "loudnorm=I=-16:TP=-2:LRA=11"
err = subprocess.run(["ffmpeg", "-hide_banner", "-i", tmp, "-af", f"{LIM},{LN}:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
m = json.loads(re.search(r"\{[^{}]*\}\s*$", err).group(0))
ln2 = f"{LN}:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-af", f"{LIM},{ln2}", "-ar", str(X.SR), OUT], check=True); os.remove(tmp); print("wrote", OUT)
