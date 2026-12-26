"""Soundtrack for gojo_vs_023.py, built from the beats.json it writes.   python gojo_vs_023_sfx.py BEATS.json OUT.wav VO_DIR [SFX_DIR]
SCP-023: walls burning open, paws and claws, growls; teeth ringing on Infinity; Gojo's hits, Red's blast, Blue's drag; the
rubber plugs hiss and the fire goes quiet, then it comes back. Recorded CC0 sounds (OpenGameArt "100 CC0 SFX", "80 CC0
creature SFX", "13 swishes", "37 hits/punches") plus synthesised layers. -16 LUFS, peaks under -1.5 dBTP."""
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
def ring(f, g, p, base=1500):                             # teeth stopping on Infinity: glassy tones
    for j, m in enumerate((1.0, 1.19, 1.42)): X.add(np.sin(2 * np.pi * base * m * t) * X.decay(sec(f) + .012 * j, .16, .001), g / 3, p)
def hum(a, b, hz, g):
    k = np.clip((t - sec(a)) / max(.1, sec(b - a)), 0, 1); X.add((np.sin(2 * np.pi * hz * t) + .5 * np.sin(2 * np.pi * hz * 1.5 * t)) * X.env(sec(a), sec(a) + .15, sec(b) - .03, sec(b) + .06) * (.4 + .6 * k), g)
def fire(f, dur, g, p=0.0):                               # a wall burning open: a whoomp, a roar, crackle
    e = X.env(sec(f), sec(f) + .2, sec(f) + dur * .5, sec(f) + dur); X.add(X.band(X.noise(), 60, 700) * e * (.8 + .2 * np.sin(2 * np.pi * 7 * t)), g, p); X.add(X.band(X.noise(), 900, 4200) * e, g * .22, p)
    X.add(X.crackle(np.interp(t, [sec(f), sec(f) + .15, sec(f) + dur * 1.4], [0, 90, 0]), 1500), g * 1.0, p)
CR = "creature/"
def growl(f, dur, g, p=0.0, hz=46):                       # a throat: rough low pulses through two formants
    e = X.env(sec(f), sec(f) + dur * .25, sec(f) + dur * .7, sec(f) + dur); fr = hz * (1 + .12 * np.sin(2 * np.pi * 1.3 * t) + .05 * np.sin(2 * np.pi * 5.1 * t)); ph = np.cumsum(fr) / X.SR; pulse = (1 - (ph % 1)) ** 5
    n = X.noise(); X.add(X.band(pulse * (.55 + .45 * n), 70, 520) * e, g, p); X.add(X.band(pulse * n, 700, 1900) * e, g * .45, p)

# ---- the corridor: air, tube lights; a low pulse while it is loose, none while the plugs are in
X.add(X.stereo(X.band(X.noise(), 40, 300), 700), .018); X.add(np.sin(2 * np.pi * 100 * t) + .4 * np.sin(2 * np.pi * 200 * t), .004)
pad = sum(np.sin(2 * np.pi * f * t + k) for k, f in enumerate((41.2, 61.8, 87.3))) / 3
X.add(X.stereo(pad * (X.env(sec(B["burns"][0]), sec(B["burns"][0]) + .8, sec(B["plug"]) - .1, sec(B["plug"]) + .1) + X.env(sec(B["heat"]), sec(B["out"]), sec(END), sec(END) + 1)), 600), .06)
b = sec(B["burns"][0]) + .5
while b < sec(B["plug"]) - .2:
    put("sfx100/wooden_02.ogg", b * 30, .13, 0, .45, 25); b += .55 if b < sec(B["bites"][0]) else .4
for f in (2, 16, 30): step(f, .1, -.2)
# ---- it comes through the walls
for k, (f, d, g, p) in enumerate(zip(B["burns"], (2.4, 1.6, .7, .7, 1.7, 1.6), (.16, .15, .07, .07, .17, .13), (.35, .35, .3, -.3, -.35, -.35))): fire(f, d, g, p); boom(f, g * 1.3, 44)
for f in B["steps"]: put(f"sfx100/wooden_0{1 + f % 3}.ogg", f, .07, 0, .6, 12); X.add(X.band(X.noise(), 2500, 7000) * X.decay(sec(f), .02, .001), .02)
growl(B["burns"][0] + 44, 1.5, .16, .25); growl(B["stare"], 1.7, .26, .05, 40); put(CR + "breath.ogg", B["stare"] + 34, .1, .1, .6, 4)
# ---- teeth on Infinity, then it rears
for k, h in enumerate(B["bites"]):
    growl(h - 11, .5, .22, .15, 62); swish(h - 4, 3 + k, .14, .2, .7); ring(h, .15, .1, 1400 + 140 * k); put("sfx100/wooden_01.ogg", h, .3, .1, 1.5); boom(h, .08, 70)
put(CR + "roar_01.ogg", B["rear"][0] - 6, .3, .1, .75, 3); ring(B["rear"][0], .12, .1, 1150); ring(B["rear"][0] + 6, .1, .15, 1260); growl(B["rear"][0], .9, .2, .1, 44)
# ---- bad dog
swish(B["punch"] - 3, 7, .22); punch(B["punch"], 17, .55, .1); boom(B["punch"], .2, 58); growl(B["punch"] + 27, .5, .06, .4, 70)
c0, c1 = B["cross"]; X.add(X.band(X.noise(), 150, 1500) * X.env(sec(c0), sec(c0 + 12), sec(c0 + 15), sec(c1)), .05)
put(CR + "roar_02.ogg", B["burst"] + 2, .3, -.3, .8, 3); swish(B["kick"] - 5, 9, .26, 0, .8); punch(B["kick"], 11, .6, -.1); boom(B["kick"], .24, 52); swish(B["kick"] + 5, 2, .12, -.3, .6)
put("sfx100/slam_02.ogg", B["land"], .2, -.3, .7, 5); X.add(X.band(X.noise(), 900, 3500) * X.env(sec(B["land"]), sec(B["land"]) + .03, sec(B["land"]) + .15, sec(B["land"]) + .4), .05, -.3); growl(B["land"] + 6, .5, .16, -.2)
# ---- Red pushes
c, g, h = B["red"]; hum(c + 4, g, 196, .025); swish(g, 9, .28, 0, .8); growl(g - 8, .5, .2, -.2, 60); put("sfx100/explosion.ogg", h, .42, -.2); boom(h, .3, 42)
w = B["slam"]; put("sfx100/slam_04.ogg", w, .32, -.3, .7, 5); put("sfx100/slam_02.ogg", w + 1, .22, -.4, .8, 3); boom(w, .26, 48); put("sfx100/slam_03.ogg", w + 16, .14, -.3, .7, 8)
X.add(X.crackle(np.interp(t, [sec(w), sec(w) + .1, sec(w) + .9], [0, 200, 0]), 800), .1); growl(B["rise"], .9, .12, -.3, 38)
# ---- Blue pulls: claws screech along the floor
c, g, o, z = B["blue"]; hum(c + 6, g, 150, .02); swish(g, 11, .2, 0, .7); boom(o, .2, 45); k = np.clip((t - sec(o)) / sec(z - o), 0, 1)
X.add(X.band(X.noise(), 150, 1800) * k ** 1.3 * X.env(sec(o), sec(o) + .1, sec(z) - .05, sec(z) + .2), .08); e = X.env(sec(o + 7), sec(o + 10), sec(o + 22), sec(o + 27))
for hz, p in ((1900, -.3), (2350, -.1), (1500, .1)): X.add(X.band(X.noise(), hz, hz * 1.25) * e * (.6 + .4 * np.sin(2 * np.pi * 23 * t)), .06, p)
hum(o, B["drop"] - 6, 98, .016); growl(B["hang"] + 4, .8, .26, -.1, 52); ring(B["hang"] + 14, .1, 0, 1300)
# ---- plugged: a thud, a hiss, and quiet
p_ = B["plug"]; swish(p_ - 3, 4, .2); put("sfx100/plop_01.ogg", p_, .4, 0, .8); punch(p_, 5, .25); X.add(X.band(X.noise(), 2500, 8000) * X.env(sec(p_), sec(p_) + .04, sec(p_) + .3, sec(p_) + 1.1), .08)
put("sfx100/wooden_01.ogg", B["drop"], .18, -.1, .6, 9); put(CR + "nose.ogg", B["sit"] + 14, .12, -.1, .7)
for j in range(5): put("sfx100/wooden_03.ogg", B["sit"] + 10 + j * 8, .05, -.2, .7, 14)
# ---- they burn out, looking at us
h0, o_ = B["heat"], B["out"]; k = np.clip((t - sec(h0)) / sec(o_ - h0), 0, 1); X.add(X.band(X.noise(), 1800, 6000) * k ** 2 * X.env(sec(h0), sec(h0) + .1, sec(o_), sec(o_) + .3), .06); X.add(X.crackle(np.interp(t, [sec(h0), sec(o_), sec(END)], [5, 80, 50]), 1500), .1)
fire(o_, 2.6, .2); boom(o_, .4, 38); growl(o_ + 2, 1.75, .36, 0, 38); put(CR + "roar_03.ogg", o_ + 1, .16, 0, .6, 4)
for ln in B["lines"]: put(os.path.join(VO, ln["file"]), ln["frame"], .8 if ln["file"] == "gojo3.wav" else .62, 0.0)

mix = X.BUS / max(1.0, np.abs(X.BUS).max() / 0.9); mix *= 1 - X.smooth((t - (t[-1] - 0.25)) / 0.25)
tmp = OUT + ".raw.wav"; sf.write(tmp, mix.T.astype(np.float32), X.SR)
LIM, LN = "alimiter=limit=0.5:attack=2:release=60:level=false", "loudnorm=I=-16:TP=-2:LRA=11"
err = subprocess.run(["ffmpeg", "-hide_banner", "-i", tmp, "-af", f"{LIM},{LN}:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
m = json.loads(re.search(r"\{[^{}]*\}\s*$", err).group(0))
ln2 = f"{LN}:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-af", f"{LIM},{ln2}", "-ar", str(X.SR), OUT], check=True); os.remove(tmp); print("wrote", OUT)
