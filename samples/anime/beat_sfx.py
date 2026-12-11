"""A soundtrack straight from a fight's beats.json (written by fight_template.py and fights built on it).
    python beat_sfx.py BEATS.json OUT.wav [VO_DIR] [SFX_DIR]
Each beat gets recorded CC0 sounds on its real frames: a swish just before the impact and a hit on it (punches),
a swish + flesh hit for sweeps (claws), a charge roar, a release whoosh, an explosion and a low boom for an energy
finisher, and a body slam when the finisher lands. Footsteps on every walk, a low pulse bed, and the voice lines
listed in beats.json ("lines": [{"file": "m1.wav", "frame": 120}], files in VO_DIR). Loudness-normalised to about
-16 LUFS with peaks under -1.5 dBTP (gentle limiter on the hits, two-pass loudnorm).
Sounds: OpenGameArt CC0 packs "37 hits/punches", "13 swishes", "100 CC0 SFX", "80 CC0 creature SFX"."""
import json, os, re, subprocess, sys
import numpy as np
import soundfile as sf
import librosa
import sfxlib as X
from sfxlib import sec

BEATS = json.load(open(sys.argv[1])); OUT = sys.argv[2]
VO = sys.argv[3] if len(sys.argv) > 3 else None
SFX = sys.argv[4] if len(sys.argv) > 4 else "/home/user/sfx_cc0"
END, FLY, CHARGE = BEATS["end"], BEATS.get("fly", 4), BEATS.get("charge", 30)
X.init(sec(END + 1), seed=len(BEATS["beats"]))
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


hit_ids = iter([5, 11, 17, 21, 27, 8, 14, 30, 2, 19, 23, 6, 12, 25] * 4)
punch = lambda f, g=0.5, p=0.0: put(f"hits/hits/hit{next(hit_ids):02d}.mp3.flac", f, g, p)
swish = lambda f, k, g=0.2, p=0.0, rate=1.0: put(f"swish/swishes/swish-{k}.wav", f, g, p, rate)
step = lambda f, g=0.07, p=0.0: put(f"sfx100/wooden_0{1 + int(f) % 3}.ogg", f, g, p, 1.1, 9)


def boom(f, g=0.35, hz=48):
    X.add(np.sin(2 * np.pi * hz * np.maximum(t - sec(f), 0)) * X.decay(sec(f), 0.7, 0.01), g)


def roar(f0, f1, g=0.06):
    e = X.env(sec(f0), sec(f0) + 0.3, sec(f1) - 0.05, sec(f1)) * np.clip((t - sec(f0)) / max(0.1, sec(f1 - f0)), 0, 1)
    X.add(X.band(X.noise(), 120, 1400) * e, g)


# ---- bed: a low pulse, ducked under the finisher
fin = next(b for b in BEATS["beats"] if b["name"] == BEATS["finisher"])
pad = sum(np.sin(2 * np.pi * f * t + k) for k, f in enumerate((46, 69, 92))) / 3
X.add(X.stereo(pad * X.env(0, 1.5, sec(END) - 1.2, sec(END)), 600), 0.05)
for k, b in enumerate(np.arange(1.0, sec(END) - 0.5, 0.5)):
    if sec(fin["hit"]) - 0.3 < b < sec(fin["hit"]) + 1.6: continue
    put("sfx100/wooden_02.ogg", b * X.FPS, 0.07 if k % 4 else 0.12, 0.0, 0.45, 25)
# ---- walks
for w in BEATS.get("walks", []):
    for f in range(w["a"] + 4, w["b"], 13): step(f, 0.07, 0.25 if w["who"] == "M" else -0.25)
# ---- the beats
for i, b in enumerate(BEATS["beats"]):
    h = b["hit"]; pan = -0.15 if b["who"] == "H" else 0.15
    if b["bone"] == "HAND":                                        # energy: charge, release, impact
        roar(h - CHARGE, h - FLY, 0.06); put("sfx100/explosion.ogg", h - CHARGE, 0.07, pan, 0.45, 20)
        swish(h - FLY - 1, 11, 0.3, pan, 0.7)
        put("sfx100/explosion.ogg", h, 0.55, -pan); boom(h, 0.35, 42)
    elif "+" in b["bone"]:                                         # a sweep: claw / slash
        swish(h - 4, 4, 0.2, pan, 0.8); punch(h, 0.4, -pan); put("creature/spit_02.ogg", h + 1, 0.08, -pan, 1.4, 3)
    else:                                                          # a punch
        swish(h - 3 - (i % 2), 7 + (i % 5), 0.18, pan); punch(h, 0.45 + 0.1 * (b["push"] > 0.25), -pan)
        if b["push"] > 0.25: boom(h, 0.12, 60)
    if b["name"] == BEATS["finisher"]: put("sfx100/slam_04.ogg", h + 22, 0.18, -pan, 0.75, 9)
# ---- extra sounds the fight script lists ("fx": [{"file": "creature/howl.ogg", "frame": 300, "gain": 0.1, "rate": 1.0, "pan": 0.0, "lp": 0}])
for fx in BEATS.get("fx", []):
    put(fx["file"], fx["frame"], fx.get("gain", 0.1), fx.get("pan", 0.0), fx.get("rate", 1.0), fx.get("lp", 0))
# ---- voice lines
for ln in BEATS.get("lines", []):
    if VO: put(os.path.join(VO, ln["file"]), ln["frame"], ln.get("gain", 0.36), ln.get("pan", 0.0))

# ---- save: plain sum, gentle peak limiter, two-pass loudnorm
mix = X.BUS / max(1.0, np.abs(X.BUS).max() / 0.9)
mix *= 1 - X.smooth((t - (t[-1] - 0.6)) / 0.6)
tmp = OUT + ".raw.wav"
sf.write(tmp, mix.T.astype(np.float32), X.SR)
LIM, LN = "alimiter=limit=0.5:attack=2:release=60:level=false", "loudnorm=I=-16:TP=-1.5:LRA=11"
err = subprocess.run(["ffmpeg", "-hide_banner", "-i", tmp, "-af", f"{LIM},{LN}:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
m = json.loads(re.search(r"\{[^{}]*\}\s*$", err).group(0))
ln2 = f"{LN}:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-af", f"{LIM},{ln2}", "-ar", str(X.SR), OUT], check=True)
os.remove(tmp)
print("wrote", OUT)
