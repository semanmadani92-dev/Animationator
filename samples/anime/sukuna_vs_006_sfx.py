"""Soundtrack for sukuna_vs_006.py, built from the beats.json it writes.   python sukuna_vs_006_sfx.py BEATS.json OUT.wav VO_DIR [SFX_DIR]
VO_DIR holds d1, d2 (the D-class) and s1, s2, s3 (Sukuna): designed voices (Qwen3-TTS VoiceDesign), not anyone's real voice.
Recorded CC0 sounds (OpenGameArt: "37 hits/punches", "13 swishes", "100 CC0 SFX", "80 CC0 creature SFX") on the exact
contact frames, a shimmer for every wound that closes (SCP-006's water), over a low pulse bed. Loudness-normalised to
about -16 LUFS with peaks under -1.5 dBTP."""
import os, subprocess, sys, json, re
import numpy as np
import soundfile as sf
import librosa
import sfxlib as X
from sfxlib import sec

B = json.load(open(sys.argv[1])); OUT, VO = sys.argv[2], sys.argv[3]
SFX = sys.argv[4] if len(sys.argv) > 4 else "/home/user/sfx_cc0"
END, FLY = B["end"], B["fly"]
HIT1, HIT2, HIT3, HOOK = B["hits"]
F_ORB, F_REL, FHIT, DEATH = B["fuga"]
X.init(sec(END + 1), seed=6)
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
grunt = lambda f, k, g=0.1, rate=1.1, p=0.2: put(f"creature/monster_0{k}.ogg", f, g, p, rate, 10)


def shimmer(f0, f1, g=0.035, base=1400):
    """a wound closing: a soft rising glassy shimmer"""
    e = X.env(sec(f0), sec(f0) + 0.08, sec(f1) - 0.15, sec(f1))
    rise = np.clip((t - sec(f0)) / max(0.1, sec(f1 - f0)), 0, 1)
    tone = sum(np.sin(2 * np.pi * base * m * (1 + 0.25 * rise) * t + m) for m in (1, 1.5, 2.01)) / 3
    X.add(tone * e * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * t)), g)


def crackle(f0, f1, g=0.03):
    e = X.env(sec(f0), sec(f0) + 0.15, sec(f1) - 0.8, sec(f1))
    X.add(X.crackle(14, 900, 5000) * e, g)


def boom(f, g=0.35, hz=48):
    X.add(np.sin(2 * np.pi * hz * np.maximum(t - sec(f), 0)) * X.decay(sec(f), 0.7, 0.01), g)


def roar_flame(f0, f1, g=0.05):
    e = X.env(sec(f0), sec(f0) + 0.3, sec(f1) - 0.05, sec(f1)) * np.clip((t - sec(f0)) / max(0.1, sec(f1 - f0)), 0, 1)
    X.add(X.band(X.noise(), 120, 1400) * e, g)


line_at = {l["file"]: l["frame"] for l in B["lines"]}
# ---- the bed: a low pulse, ducked for the big moments; the spring's faint trickle under it all
pad = sum(np.sin(2 * np.pi * f * t + k) for k, f in enumerate((46, 69, 92))) / 3
pad *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.08 * t)
X.add(X.stereo(pad * X.env(0, 1.5, sec(END) - 1.2, sec(END)), 600), 0.05)
X.add(X.band(X.noise(), 1800, 6000) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.7 * t)) * X.env(0, 0.5, sec(END) - 0.8, sec(END)), 0.006)
for k, b in enumerate(np.arange(sec(80), sec(END) - 0.5, 0.5)):
    if sec(FHIT) - 0.3 < b < sec(FHIT) + 1.6: continue
    put("sfx100/wooden_02.ogg", b * X.FPS, 0.06 if k % 4 else 0.1, 0.0, 0.45, 25)
# ---- he walks in from the spring, dripping
for a, b in B["walks"]:
    for f in range(a + 4, b, 15): step(f, 0.07, 0.25)
for f in range(10, FHIT - 10, 19): drip(f + 6, 0.035, 0.2)
put(os.path.join(VO, "d1.wav"), line_at["d1.wav"], 0.36, 0.15)
# ---- jab, cross (bruises heal), his punch back
swish(HIT1 - 3, 7, 0.16, -0.1); punch(HIT1, 0.45); shimmer(HIT1 + 6, HIT1 + 22, 0.02)
swish(HIT2 - 4, 9, 0.18, -0.1); punch(HIT2, 0.5); shimmer(HIT2 + 6, HIT2 + 22, 0.02)
swish(HIT3 - 4, 4, 0.2, 0.1, 0.9); punch(HIT3, 0.42, -0.2)
# ---- Dismantle: invisible blades, each a fast thin swish and a cut; every cut closes with a shimmer
for i, r in enumerate(B["dis"]):
    swish(r, 1 + (i * 5) % 13, 0.16, 0.2 * np.sin(i), 1.6)
    put("sfx100/metal_03.ogg", r + FLY, 0.05, 0.2, 1.9, 3)
    put(f"hits/hits/hit{(3 + i * 7) % 28 + 1:02d}.mp3.flac", r + FLY, 0.16, 0.2)
for h0, h1 in B["heals"]: shimmer(h0, h1, 0.022)
grunt(B["dis"][0] + FLY + 2, 3, 0.08); grunt(B["dis"][6] + FLY + 2, 1, 0.08)
put(os.path.join(VO, "d2.wav"), line_at["d2.wav"], 0.36, 0.15)
# ---- the hook; "It heals cuts? Then burn."
swish(HOOK - 4, 3, 0.22, 0.0, 0.8); punch(HOOK, 0.6); boom(HOOK, 0.12, 60); shimmer(HOOK + 8, HOOK + 26, 0.02)
put(os.path.join(VO, "s1.wav"), line_at["s1.wav"], 0.4, -0.15)
# ---- Fuga: the flame in his hand, drawn out into an arrow; fired; the body burns and falls
put("sfx100/explosion.ogg", F_ORB, 0.08, -0.2, 0.45, 20)
roar_flame(F_ORB, F_REL, 0.06)
swish(F_REL - 1, 11, 0.3, 0.1, 0.7)
put("sfx100/explosion.ogg", FHIT, 0.55, 0.2); boom(FHIT, 0.35, 42)
crackle(FHIT + 2, FHIT + 200, 0.035)
put("sfx100/slam_04.ogg", DEATH + 22, 0.18, 0.3, 0.75, 9)
put(os.path.join(VO, "s2.wav"), line_at["s2.wav"], 0.4, -0.1)
# ---- the alarm: Procedure 006-Xi-12 (a two-tone siren, quiet, under everything)
al = B["alarm"]
siren = np.sin(2 * np.pi * np.where(((t - sec(al)) * 1.6) % 1 < 0.5, 660, 520) * t)
X.add(siren * X.env(sec(al), sec(al) + 0.2, sec(END) - 1.0, sec(END)), 0.022)
# ---- the veins pulse, the fingers twitch: a low heartbeat and a shimmer on each twitch
for f in range(B["vein"], END - 10, 21): boom(f, 0.12, 55); boom(f + 6, 0.07, 50)
for f in B["twitch"]:
    put("sfx100/wooden_01.ogg", f, 0.05, 0.25, 1.6, 4); shimmer(f, f + 16, 0.03, 1100)
put(os.path.join(VO, "s3.wav"), line_at["s3.wav"], 0.4, -0.1)
boom(END - 20, 0.2, 40)

# ---- save: plain sum, a gentle peak limiter, then two-pass loudness normalisation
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
