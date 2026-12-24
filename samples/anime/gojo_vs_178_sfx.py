"""Soundtrack for gojo_vs_178.py, built from the beats.json it writes.   python gojo_vs_178_sfx.py BEATS.json OUT.wav VO_DIR [SFX_DIR]
SCP-178's entities make no sound (the article says so): no growls, no steps. You only hear what they do to things: the claws
ringing on Infinity, the floor being ripped, the air moving. Then Gojo's hits, Blue's pull, Red's blast, the wall, and silence.
Recorded CC0 sounds (OpenGameArt "100 CC0 SFX", "13 swishes", "37 hits/punches") plus synthesised layers. -16 LUFS, peaks under -1.5 dBTP."""
import json, os, re, subprocess, sys
import numpy as np
import soundfile as sf
import librosa
import sfxlib as X
from sfxlib import sec

B = json.load(open(sys.argv[1])); OUT = sys.argv[2]; VO = sys.argv[3]
SFX = sys.argv[4] if len(sys.argv) > 4 else os.path.expanduser("~/sfx_cc0")
END = B["end"]; X.init(sec(END + 1), seed=178); t = X.t; _c = {}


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


# ---- room tone and the tube lights; a low pulse once they are there, gone when the room is empty, back through the lenses
X.add(X.stereo(X.band(X.noise(), 40, 300), 700), 0.018); X.add(np.sin(2 * np.pi * 100 * t) + .4 * np.sin(2 * np.pi * 200 * t), 0.004)
s0, s1 = B["split"]
pad = sum(np.sin(2 * np.pi * f * t + k) for k, f in enumerate((49, 73.5, 98))) / 3
X.add(X.stereo(pad * (X.env(sec(B["eyes"]), sec(B["eyes"]) + .6, sec(s0), sec(s1)) + X.env(sec(B["lens"][0]), sec(B["lens"][1]) + 1, sec(END), sec(END) + 1)), 600), 0.055)
b = B["turn"] / 30 + .4
while b < sec(B["blue"][2]):
    put("sfx100/wooden_02.ogg", b * 30, 0.13, 0, 0.45, 25); b += .5 if b < sec(B["claws"][3]) else .4
for f in (2, 15, 28): step(f, .1, -.2)
# ---- Six Eyes: a rising breath, then a soft low hit and a shimmer as the two pictures slide together
e = B["eyes"]; X.add(X.band(X.noise(), 600, 5000) * X.env(sec(e) - .45, sec(e) - .03, sec(e), sec(e) + .06), 0.05); boom(e, .22, 55); put("sfx100/gong_02.ogg", e, .1, 0, .7, 3)
for j, hz in enumerate((740, 1110, 1480)): X.add(np.sin(2 * np.pi * hz * t) * X.decay(sec(e) + .05 * j, .5, .05), .012, (-.5, .5, 0)[j])
# ---- they are silent: only the air moves when they lean in
swish(B["lean"][0] + 8, 3, .05, -.4, .45); swish(B["face"] + 6, 5, .05, .4, .45)
swish(B["poke"] - 4, 8, .14, 0, 1.2); punch(B["poke"], 5, .2, .1)
X.add(X.stereo(X.band(X.noise(), 80, 500) * X.env(sec(B["turn"]), sec(B["turn"]) + .05, sec(B["turn"]) + .3, sec(B["turn"]) + 1.0), 500), .07); boom(B["turn"], .28, 41); put("sfx100/gong_01.ogg", B["turn"], .1, 0, .5, 6)
# ---- the claws
for n, (h, p) in enumerate(zip(B["claws"], B["pans"])):
    swish(h - 4, 1 + (n * 5) % 13, .2, p, .8); ring(h, .13 if n < 2 else .1, p, 1400 + 130 * (n % 4)); rip(h + 2, .06, -p); boom(h, .06, 70)
T = B["table"]; put("sfx100/slam_03.ogg", T, .22, .2, .9); put("sfx100/metal_04.ogg", T + 1, .12, .3, .9); put("sfx100/metal_07.ogg", T + 20, .09, .1, 1.0); put("sfx100/metal_02.ogg", T + 27, .06, -.1, 1.1)
# ---- he goes in
swish(B["kick"] - 4, 9, .24, 0, .85); punch(B["kick"], 11, .55, .15); boom(B["kick"], .2, 58); swish(B["kick"] + 4, 2, .12, .4, .7)
swish(B["punch"] - 3, 7, .22); punch(B["punch"], 17, .55, .15); boom(B["punch"], .2, 58)
# ---- Blue: a suction that rises until everything is in the point
c, g, o, z = B["blue"]; hum(c + 6, g, 150, .02); swish(g, 11, .2, 0, .7); boom(o, .2, 45)
k = np.clip((t - sec(o)) / sec(z - o), 0, 1); X.add(X.band(X.noise(), 150, 1800) * k ** 1.5 * X.env(sec(o), sec(o) + .1, sec(z) - .05, sec(z) + .15), .09)
f = o + 3.0
while f < z: u = (f - o) / (z - o); swish(f, 1 + int(f) % 13, .04 + .06 * u, .4, 1 + .4 * u); f += 6 - 3 * u
hum(o, B["red"][1], 98, .02)
# ---- Red: the blast, the wall, and two pictures coming apart into nothing
c, g, h = B["red"]; hum(c + 4, g, 196, .025); swish(g, 9, .28, 0, .8); put("sfx100/explosion.ogg", h, .45, .2); boom(h, .3, 42)
w = B["wall"]; put("sfx100/slam_04.ogg", w, .3, .3, .7, 5); put("sfx100/slam_02.ogg", w + 2, .22, .4, .8, 3); boom(w, .24, 50)
X.add(X.crackle(np.interp(t, [sec(w), sec(w) + .1, sec(w) + .9], [0, 220, 0]), 800), .12)
for j, (a, bb) in enumerate(((660, 330), (990, 1980))): X.add(X.osc(np.interp(t, [sec(s0), sec(s1)], [a, bb])) * X.env(sec(s0), sec(s0) + .2, sec(s1) - .3, sec(s1)), .016, (-.7, .7)[j])
# ---- the glasses over our eyes: cardboard; then the heads turn, and the last one comes
a, bb = B["lens"]; put("sfx100/paper_02.ogg", a + 2, .25, 0, .8); put("sfx100/paper_03.ogg", bb - 4, .2, .1, .9); boom(bb, .15, 45)
for j in range(8): put("sfx100/wooden_01.ogg", B["snap"] + 2 + j, .045, .6 * np.sin(j * 2.1), .8, 6)
n_ = B["lunge"]; r = X.env(sec(B["snap"]) + .6, sec(n_), sec(n_), sec(n_) + .02); X.add(X.band(X.noise(), 200, 2500) * r ** 3, .1)
swish(n_ - 3, 4, .35, 0, .7); put("sfx100/slam_01.ogg", n_, .3, 0, .8); boom(n_, .35, 40)
for j in range(3): rip(n_ + j, .12, (-.3, 0, .3)[j])
for ln in B["lines"]: put(os.path.join(VO, ln["file"]), ln["frame"], .6, 0.0)

mix = X.BUS / max(1.0, np.abs(X.BUS).max() / 0.9); mix *= 1 - X.smooth((t - (t[-1] - 0.25)) / 0.25)
tmp = OUT + ".raw.wav"; sf.write(tmp, mix.T.astype(np.float32), X.SR)
LIM, LN = "alimiter=limit=0.5:attack=2:release=60:level=false", "loudnorm=I=-16:TP=-2:LRA=11"
err = subprocess.run(["ffmpeg", "-hide_banner", "-i", tmp, "-af", f"{LIM},{LN}:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
m = json.loads(re.search(r"\{[^{}]*\}\s*$", err).group(0))
ln2 = f"{LN}:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-af", f"{LIM},{ln2}", "-ar", str(X.SR), OUT], check=True); os.remove(tmp); print("wrote", OUT)
