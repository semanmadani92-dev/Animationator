"""Soundtrack for gojo_vs_3008.py, built from the beats.json it writes.   python gojo_vs_3008_sfx.py BEATS.json OUT.wav VO_DIR [SFX_DIR]
SCP-3008: the hum of a big store and its lamps, relays clunking off bank by bank, the staff's announcement (the same voice as in
the D-class episode, scp3008/07_w1.wav on dclass-episodes, copied to VO_DIR/staff.wav), hands ringing on Infinity, Gojo's hits, a
horde of feet, Blue's drag, Hollow Purple and the rows it goes through. Recorded CC0 sounds (OpenGameArt "100 CC0 SFX",
"13 swishes", "37 hits/punches") plus synthesised layers. -16 LUFS, peaks under -1.5 dBTP."""
import json, os, re, subprocess, sys
import numpy as np
import soundfile as sf
import librosa
import sfxlib as X
from sfxlib import sec

B = json.load(open(sys.argv[1])); OUT = sys.argv[2]; VO = sys.argv[3]
SFX = sys.argv[4] if len(sys.argv) > 4 else os.path.expanduser("~/sfx_cc0")
END = B["end"]; X.init(sec(END + 1), seed=3008); t = X.t; _c = {}; rng = np.random.default_rng(3)


def smp(name, rate=1.0, lp=0):
    k = (name, rate, lp)
    if k not in _c:
        y, sr = sf.read(name if os.path.isabs(name) else os.path.join(SFX, name)); y = y if y.ndim == 1 else y.mean(1)
        y = librosa.resample(y, orig_sr=sr, target_sr=int(X.SR / rate))
        if lp: w = np.hanning(lp + 2); y = np.convolve(y, w / w.sum(), "same")
        _c[k] = y / (np.abs(y).max() + 1e-9)
    return _c[k]


def put(name, f, gain, pan=0.0, rate=1.0, lp=0, cut=None):
    y = smp(name, rate, lp)
    if cut: n = int(cut / rate * X.SR); y = y[:n] * np.clip((n - np.arange(min(n, len(y)))) / (.08 * X.SR), 0, 1)
    s = int(sec(f) * X.SR)
    if s >= X.N or s < 0: return
    n = min(len(y), X.N - s); a = (pan + 1) * np.pi / 4; X.BUS[0, s:s + n] += gain * np.cos(a) * y[:n]; X.BUS[1, s:s + n] += gain * np.sin(a) * y[:n]


swish = lambda f, k, g=0.2, p=0.0, rate=1.0: put(f"swish/swishes/swish-{k}.wav", f, g, p, rate)
step = lambda f, g=0.08, p=0.0, r=1.0: put(f"sfx100/wooden_0{1 + int(f) % 3}.ogg", f, g, p, r, 9)
punch = lambda f, k, g=0.5, p=0.0: put(f"hits/hits/hit{k:02d}.mp3.flac", f, g, p)
def boom(f, g=0.35, hz=48): X.add(np.sin(2 * np.pi * hz * np.maximum(t - sec(f), 0)) * X.decay(sec(f), 0.7, 0.01), g)
def ring(f, g, p, base=1300):
    for j, m in enumerate((1.0, 1.19, 1.42)): X.add(np.sin(2 * np.pi * base * m * t) * X.decay(sec(f) + .012 * j, .16, .001), g / 3, p)
def hum(a, b, hz, g):
    k = np.clip((t - sec(a)) / max(.1, sec(b - a)), 0, 1); X.add((np.sin(2 * np.pi * hz * t) + .5 * np.sin(2 * np.pi * hz * 1.5 * t)) * X.env(sec(a), sec(a) + .15, sec(b) - .03, sec(b) + .06) * (.4 + .6 * k), g)
def clunk(f, g, p=0.0): put("sfx100/slam_03.ogg", f, g, p, 1.3, 4); X.add(X.band(X.noise(), 1200, 5000) * X.decay(sec(f), .012, .001), g * .3, p)

# ---- the store: air, lamp hum while the lights are on, a very soft two-chord shop tune by day
off, on, off2 = sec(B["off"] + 14), sec(B["on"]), sec(B["off2"]); b0, b1 = map(sec, B["blink"])
lit = np.clip((1 - X.smooth((t - off) / .5)) + X.smooth((t - on) / .4) * (1 - X.smooth((t - off2) / .1)), 0, 1) * (1 - (t > b0) * (t < b1))
X.add(X.stereo(X.band(X.noise(), 40, 320), 700), .02); X.add((np.sin(2 * np.pi * 100 * t) + .5 * np.sin(2 * np.pi * 200 * t) + .25 * np.sin(2 * np.pi * 300 * t)) * lit, .010)
beat = .5
for n in range(int(t[-1] / beat)):
    f0 = (392, 493.9, 587.3, 740, 659.3, 587.3, 493.9, 440)[n % 8] * (1 if n // 8 % 2 == 0 else 8 / 9); a = n * beat
    if a < off - .2 or on + .4 < a < b0 - .1: X.add(X.band(np.sin(2 * np.pi * f0 * t) + .3 * np.sin(4 * np.pi * f0 * t), 300, 2400) * X.decay(a, .28, .01), .030)
dark = 1 - lit; pad = sum(np.sin(2 * np.pi * f * t + k) for k, f in enumerate((41.2, 61.8, 87.3))) / 3; X.add(X.stereo(pad * dark, 600), .06)
for f in range(4, 40, 13): step(f, .1, -.2)
for f in range(44, B["off"], 15): step(f, .045, .3 * np.sin(f), .8); step(f + 6, .03, -.3 * np.sin(f), 1.2)
for k in range(9): clunk(B["off"] + k * 2.1, .06 + .035 * k, .4 * (-1) ** k)
boom(B["off"] + 19, .32, 44)
# ---- the staff speak, turn, run
def staff(f, g, crowd=False):         # the crowd only says the first sentence: "The store is now closed."
    cut = 1.5 if crowd else None; put(os.path.join(VO, "staff.wav"), f, g, cut=cut)
    if crowd:
        for k in range(7): put(os.path.join(VO, "staff.wav"), f + 1.2 * k + .7, g * .20, (-.9, .8, -.5, .5, -.2, .9, .1)[k], (.84, 1.08, .92, 1.18, .78, 1.0, .88)[k], 6, cut)
staff(B["staff"][0], .52); X.add(X.band(X.noise(), 200, 900) * X.env(sec(B["turn"]), sec(B["turn"]) + .05, sec(B["turn"]) + .1, sec(B["turn"]) + .3), .05)
for k in range(46): step(B["rush"] + rng.uniform(0, 1.7) * 30, rng.uniform(.05, .11), rng.uniform(-.8, .8), rng.uniform(.8, 1.3))
b = sec(B["rush"])
while b < sec(B["blue"][2]): put("sfx100/wooden_02.ogg", b * 30, .13, 0, .45, 25); b += .42
for k, (h, i) in enumerate(B["hits"]):
    p = (.35, .4, .2, -.3, -.5, -.4, 0)[i]; swish(h - 4, 2 + k % 6, .15, p, .85); ring(h, .16, p, 1150 + 90 * (k % 4)); put("sfx100/wooden_01.ogg", h, .22, p, 1.2); boom(h, .07, 70)
f = B["pulse"]; boom(f, .34, 46); X.add(X.band(X.noise(), 120, 1600) * X.env(sec(f), sec(f) + .03, sec(f) + .1, sec(f) + .6), .13); ring(f, .16, 0, 760)
for k in range(8): step(f + 10 + k * 1.6, .1, rng.uniform(-.7, .7), .7)
# ---- three hits
for nm, k, hz, p in (("kick", 11, 52, .1), ("punch", 17, 58, .1), ("punt", 23, 50, .15)): f = B[nm]; swish(f - 5, 9 if nm != "punch" else 7, .26, 0, .85); punch(f, k, .6, p); boom(f, .22, hz)
for k, f in enumerate(B["land"]): put("sfx100/slam_02.ogg", f, .17, .4, .8, 6); boom(f, .1, 60)
swish(B["punt"] + 2, 2, .16, .4, .6); f = B["crash"]; put("sfx100/slam_04.ogg", f, .34, .5, .8, 4); boom(f, .22, 50)
for k in range(12): put(f"sfx100/wooden_0{1 + k % 3}.ogg", f + 8 + rng.uniform(0, 34), rng.uniform(.08, .16), rng.uniform(.2, .8), rng.uniform(.55, .8), 14)
# ---- the horde
for k in range(120): f = B["horde"] - 6 + 76 * rng.random(); step(f, .025 + .085 * (f - B["horde"] + 6) / 76, rng.uniform(-.6, .6), rng.uniform(.75, 1.35))
X.add(X.band(X.noise(), 50, 260) * X.env(sec(B["horde"]) - .3, sec(B["blue"][2]), sec(B["blue"][2]) + .3, sec(B["blue"][2]) + .8), .10)
# ---- Blue pulls, then Blue and Red become Purple
c, g, o = B["blue"]; pc, mg, pg = B["pur"]; hum(c + 6, g, 150, .02); swish(g, 11, .2, 0, .7); boom(o, .22, 45)
k = np.clip((t - sec(o)) / 1.4, 0, 1); X.add(X.band(X.noise(), 150, 1800) * k * X.env(sec(o), sec(o) + .1, sec(pc), sec(pc) + .6), .09); hum(o, pg - 2, 98, .016)
for j in range(16): put(f"sfx100/wooden_0{1 + j % 3}.ogg", o + 12 + j * 3.4, .12, .3 * np.sin(j), rng.uniform(.6, 1.1), 9)
hum(pc + 8, mg, 220, .02); hum(pc + 14, mg, 330, .013); ring(mg, .22, 0, 660); boom(mg, .2, 52)
X.add(X.osc(np.interp(t, [sec(mg), sec(pg)], [110, 330])) * X.env(sec(mg), sec(pg) - .1, sec(pg) - .06, sec(pg)), .05)
put("sfx100/explosion.ogg", pg + 4, .46, .1, .8); boom(pg + 4, .42, 38); X.add(X.band(X.noise(), 60, 1400) * X.env(sec(pg), sec(pg) + .15, sec(pg) + 1.0, sec(pg) + 2.3), .12)
for j, f in enumerate(B["holes"][:14]): put("sfx100/slam_02.ogg", f + j * 1.2, .26 * .86 ** j, .3, .7 - .02 * j, 3 + 2 * j)
for j in range(10): put(f"sfx100/wooden_0{1 + j % 3}.ogg", pg + 26 + j * 4 + rng.uniform(-2, 2), .09, rng.uniform(0, .7), rng.uniform(.5, .9), 16)
# ---- lights back, the door, the blink, dark
for k in range(4): clunk(B["on"] + k * 3, .12, .3 * (-1) ** k)
f = B["tt"] + 26; [X.add(np.sin(2 * np.pi * hz * t) * X.decay(sec(f) + d, .5, .005), .035) for hz, d in ((880, 0), (1108.7, .12))]
clunk(B["blink"][0], .3); clunk(B["blink"][1], .22); X.add(X.band(X.noise(), 90, 500) * X.env(b1, b1 + .1, b1 + .3, b1 + 1.2), .05)
clunk(B["off2"], .4); boom(B["off2"] + 1, .42, 40); staff(B["staff"][1], .42, True)
for f in B["blips"]: clunk(f, .3); boom(f + 2, .28, 44); [step(f + 3 + k, .09, .6 * (-1) ** k, .8) for k in range(3)]
for ln in B["lines"]:                    # everything else ducks under his lines
    n = len(smp(os.path.join(VO, ln["file"]))) / X.SR; a = sec(ln["frame"]); X.BUS *= 1 - .5 * X.env(a - .1, a + .05, a + n - .05, a + n + .15)
for ln in B["lines"]: put(os.path.join(VO, ln["file"]), ln["frame"], .8 if ln["file"] in ("gojo5.wav", "gojo7.wav") else .66)

mix = X.BUS / max(1.0, np.abs(X.BUS).max() / 0.9); mix *= 1 - X.smooth((t - (t[-1] - 0.25)) / 0.25)
tmp = OUT + ".raw.wav"; sf.write(tmp, mix.T.astype(np.float32), X.SR)
LIM, LN = "alimiter=limit=0.5:attack=2:release=60:level=false", "loudnorm=I=-16:TP=-2:LRA=11"
err = subprocess.run(["ffmpeg", "-hide_banner", "-i", tmp, "-af", f"{LIM},{LN}:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
m = json.loads(re.search(r"\{[^{}]*\}\s*$", err).group(0))
ln2 = f"{LN}:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-af", f"{LIM},{ln2}", "-ar", str(X.SR), OUT], check=True); os.remove(tmp); print("wrote", OUT)
