"""Soundtrack for gojo_vs_939.py (timings mirror it).   python gojo_vs_939_sfx.py OUT.wav HELP_ME.wav SATORU.wav [SFX_DIR]
Recorded CC0 sounds (OpenGameArt: "37 hits/punches", "13 swishes", "100 CC0 SFX", "80 CC0 creature SFX") on the exact
contact frames, a low pulse bed, and the 939's mimicry: two short whispers made with a designed voice (not anyone's real
voice), put through the same "almost right" filter as the D-class episode. Mixed quiet: loudness-normalised to about
-16 LUFS with peaks under -1.5 dBTP (ffmpeg loudnorm)."""
import os, subprocess, sys
import numpy as np
import soundfile as sf
import librosa
import sfxlib as X
from sfxlib import sec

OUT, HELP, SATORU = sys.argv[1], sys.argv[2], sys.argv[3]
SFX = sys.argv[4] if len(sys.argv) > 4 else "/home/user/sfx_cc0"
# ---- timings (frames, 30 fps): same as gojo_vs_939.py
G_IN0, G_IN1, PROWL1, NOTICE, CHG0, LEAP0, STOP = 28, 74, 60, 62, 82, 98, 106
JAB0 = 128; FLICK = JAB0 + 5
LAND1, SLID1, DROP0, DROP1, BWALK0, BWALK1, MIM1A, MIM1B = 146, 160, 150, 168, 172, 232, 184, 216
ACH0, ALEAP, CROSS0 = 214, 232, 233; CROSS = CROSS0 + 7
ALAND, BCH0, BSWIPE, BSTOP, TURN1A, TURN1B, HOOK0 = 252, 238, 252, 258, 258, 268, 268; HOOK = HOOK0 + 6
CR0, BLUE0, LUNGE2, BORB, BUP0, BUP1, CLASH, DROP2, FLOOR2 = 290, 294, 300, 302, 306, 316, 326, 330, 342
BBACK1, BCH2, RED0, RORB, SHOOT_R = 370, 372, 374, 380, 396
RREL = SHOOT_R + 3; RHIT = RREL + 8; BLOWN = RHIT + 34
MIM2A, MIM2B = 456, 494
HP0, HP_BLUE, HP_RED, HP_SPIRAL, HP_MERGE, ACH2, SHOOT_P = 520, 530, 546, 562, 588, 590, 604
LAUNCH = SHOOT_P + 3; PHIT = LAUNCH + 8
EXIT, GWALK0, GWALK1, VOICE, TURN5A, TURN5B, PACK0, BLIND, END = 640, 702, 758, 760, 772, 792, 784, 884, 959
PACK_JAW = (804, 818, 832, 846)

X.init(sec(END + 1), seed=939)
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
step = lambda f, g=0.1, p=0.0: put(f"sfx100/wooden_0{1 + int(f) % 3}.ogg", f, g, p, 1.0, 9)
claw = lambda f, g=0.05, p=0.0: put(f"sfx100/wooden_0{1 + int(f) % 3}.ogg", f, g, p, 0.62, 2)       # claw ticks on concrete
growl = lambda f, k, g=0.22, rate=0.6, p=0.1: put(f"creature/monster_0{k}.ogg", f, g, p, rate, 9)
breath = lambda f, g=0.25, rate=0.7, p=0.0: put("creature/breath.ogg", f, g, p, rate, 5)
snap = lambda f, g=0.12, p=0.0: put("sfx100/wooden_02.ogg", f, g, p, 1.25, 3)                     # jaws snapping shut


def ripple(f, g=0.06):
    """Infinity: a glassy shimmer (high band noise, fast tremolo)"""
    e = X.env(sec(f) - 0.02, sec(f) + 0.05, sec(f) + 0.5, sec(f) + 0.9)
    X.add(X.band(X.noise(), 3500, 9000) * e * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * t)), g)


def orb_hum(f0, f1, hz, g=0.03):
    e = X.env(sec(f0), sec(f0) + 0.2, sec(f1) - 0.1, sec(f1))
    X.add(X.stereo(X.osc(hz + 30 * np.sin(2 * np.pi * 0.7 * t)) * e, 400), g)


def boom(f, g=0.35, hz=48):
    X.add(np.sin(2 * np.pi * hz * np.maximum(t - sec(f), 0)) * X.decay(sec(f), 0.7, 0.01), g)


# ---- the bed: a low pulse, ducked for the big moments
pad = sum(np.sin(2 * np.pi * f * t + k) for k, f in enumerate((49, 73.4, 98))) / 3
pad *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.09 * t)
X.add(X.stereo(pad * X.env(0, 1.5, sec(END) - 1.2, sec(END)), 600), 0.05)
for k, b in enumerate(np.arange(sec(CHG0), sec(END) - 0.5, 0.5)):
    if sec(PHIT) - 0.3 < b < sec(PHIT) + 1.4 or sec(VOICE) - 0.2 < b < sec(TURN5B): continue
    put("sfx100/wooden_02.ogg", b * X.FPS, 0.08 if k % 4 else 0.13, 0.0, 0.45, 25)

# ---- it prowls; Gojo walks in
for f in range(2, PROWL1, 7): claw(f, 0.05, 0.3)
breath(10, 0.22); growl(NOTICE, 3, 0.2)
for f in range(G_IN0 + 4, G_IN1, 15): step(f, 0.09, -0.3)
# ---- charge, leap, Infinity, the jab
for f in range(CHG0, LEAP0, 4): claw(f, 0.08, 0.1)
growl(LEAP0 - 2, 1, 0.25, 0.75); swish(LEAP0, 3, 0.18)
ripple(STOP, 0.07)
for f in range(STOP + 2, FLICK, 7): snap(f, 0.1)
swish(FLICK - 4, 7, 0.18); punch(FLICK, 0.5); growl(FLICK + 3, 2, 0.18, 0.8)
put("sfx100/slam_01.ogg", LAND1, 0.12, 0.2, 0.8, 9); [claw(f, 0.07, 0.25) for f in range(LAND1 + 2, SLID1, 3)]
# ---- the second one drops; "help me..."
put("sfx100/slam_02.ogg", DROP1, 0.12, 0.3, 0.75, 9)
for f in range(BWALK0, BWALK1, 8): claw(f, 0.05, 0.35 - 0.6 * (f - BWALK0) / (BWALK1 - BWALK0))
put(HELP, MIM1A + 2, 0.32, 0.4)
# ---- the cross mid-leap; the bite stops on Infinity; the hook
for f in range(ACH0, ALEAP, 4): claw(f, 0.08, 0.15)
swish(CROSS - 4, 9, 0.2); punch(CROSS, 0.55); growl(CROSS + 2, 1, 0.2, 0.9)
for f in range(BWALK1 + 2, BSWIPE, 4): claw(f, 0.07, -0.3)
growl(BSWIPE - 2, 3, 0.22, 0.75); ripple(BSTOP, 0.07); [snap(f, 0.09, -0.2) for f in range(BSTOP + 2, HOOK, 6)]
swish(HOOK - 4, 4, 0.2, -0.2); punch(HOOK, 0.55, -0.2)
# ---- Blue: a deep pull, then the clash
orb_hum(BORB, DROP2, 70, 0.04)
X.add(X.band(X.noise(), 80, 600) * X.env(sec(BUP0), sec(BUP1), sec(CLASH) - 0.05, sec(CLASH)) * np.linspace(0, 1, X.N), 0.05)   # rising suck
punch(CLASH, 0.45); boom(CLASH, 0.22, 60); growl(CLASH + 1, 2, 0.2, 0.9)
put("sfx100/slam_03.ogg", FLOOR2, 0.12, -0.3, 0.8, 9); put("sfx100/slam_01.ogg", FLOOR2 + 1, 0.12, 0.3, 0.8, 9)
# ---- Red
orb_hum(RORB, RREL, 180, 0.03); swish(RREL - 1, 11, 0.22, -0.3, 0.8)
put("sfx100/explosion.ogg", RHIT, 0.45, -0.4); boom(RHIT, 0.3)
# ---- "Satoru...", then Hollow Purple
put(SATORU, MIM2A + 4, 0.34, 0.3)
f = HP_BLUE + 4.0
while f < LAUNCH:                                                       # whirr that speeds up and gets louder
    u = (f - HP_BLUE) / (LAUNCH - HP_BLUE)
    swish(f, 1 + int(f) % 13, 0.03 + 0.09 * u, 0.0, 1.2); f += 5 - 2.8 * u
orb_hum(HP_BLUE, LAUNCH, 110, 0.025); orb_hum(HP_RED, LAUNCH, 165, 0.02)
for f in range(ACH2, PHIT, 4): claw(f, 0.08, 0.2)
swish(LAUNCH - 1, 9, 0.3, 0.0, 0.7)
put("sfx100/explosion.ogg", PHIT, 0.55); boom(PHIT, 0.35, 42)
X.add(X.band(X.noise(), 1500, 6000) * X.env(sec(PHIT), sec(PHIT) + 0.1, sec(PHIT) + 0.8, sec(PHIT) + 2.2), 0.03)   # embers crackle
# ---- he walks off; his name again, from everywhere; the pack
for f in range(GWALK0 + 6, GWALK1, 15): step(f, 0.09, -0.2)
for k, (d, p, rate) in enumerate(((0, 0.6, 1.0), (5, -0.6, 0.94), (11, 0.2, 1.06), (16, -0.3, 0.9))):
    put(SATORU, VOICE + d, 0.2 if k else 0.3, p, rate)
for i, f in enumerate(PACK_JAW): growl(f, 1 + i % 3, 0.14, 0.55 + 0.05 * i, 0.3 * (i - 1.5)); breath(f + 3, 0.12, 0.6 + 0.04 * i, 0.2 * i - 0.3)
for f in range(PACK0, END - 10, 5): claw(f, 0.04, 0.3 * np.sin(f))

# ---- save: plain sum, then loudness normalisation (no limiter, no clipping)
mix = X.BUS / max(1.0, np.abs(X.BUS).max() / 0.9)
mix *= 1 - X.smooth((t - (t[-1] - 0.6)) / 0.6)
tmp = OUT + ".raw.wav"
sf.write(tmp, mix.T.astype(np.float32), X.SR)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", str(X.SR), OUT], check=True)
os.remove(tmp)
print("wrote", OUT)
