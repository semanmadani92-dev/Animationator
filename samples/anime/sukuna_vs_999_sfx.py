"""Soundtrack for sukuna_vs_999.py (timings mirror it).   python3 sukuna_vs_999_sfx.py OUT.wav
Sukuna's laugh is synthesised here (a pulse train through 'ah' vowel formants), not anyone's recorded voice."""
import sys, numpy as np
import sfxlib as X
from sfxlib import sec

ENTER, ARRIVE, FLICK, SLASH, MERGE = 30, 105, 118, 128, 178
LEAP, LAND, TICKLE0, TICKLE1, GETUP, HOP, HAT, LEAVE, END = 214, 230, 236, 392, 392, 440, 462, 520, 600
X.init(sec(END + 1), seed=9)
t = X.t
X.ambience(0.1)
X.drone(0, sec(SLASH + 40), 38, 0.16)                        # tense at first...


def gurgle(t0, dur, gain=1.0, pitch=1.0, p=0.0):
    """999's happy wet cooing: a bubbly warble"""
    e = X.env(t0, t0 + 0.08, t0 + dur - 0.15, t0 + dur)
    f = pitch * (420 + 170 * np.sin(2 * np.pi * 1.8 * t) + 60 * np.sin(2 * np.pi * 9 * t))
    ph = 2 * np.pi * np.cumsum(f) / X.SR
    bub = 0.55 + 0.45 * (np.sin(2 * np.pi * 13 * t) > 0.1)
    X.add((np.sin(ph) + 0.35 * np.sin(2 * ph)) * bub * e, 0.07 * gain, p)


def squish(t0, gain=1.0, p=0.0):
    X.add(X.band(X.noise(), 150, 1800) * X.decay(t0, 0.09, 0.003) + X.osc(np.maximum(70, 220 - 400 * np.maximum(t - t0, 0))) * X.decay(t0, 0.07), 0.35 * gain, p)


def laugh(t0, n, rate=0.16, f0=150, gain=1.0):
    """'ha-ha-ha': voiced bursts through the 'ah' formants, with a breathy 'h' at the start of each"""
    v = np.zeros(X.N)
    for k in range(n):
        a = t0 + k * rate * (1 + 0.15 * np.sin(k)); e = X.env(a, a + 0.02, a + rate * 0.55, a + rate * 0.85)
        f = f0 * (1.15 - 0.25 * k / n) * (1 + 0.04 * np.sin(2 * np.pi * 5 * t))
        v += np.sign(np.sin(2 * np.pi * np.cumsum(f) / X.SR)) * e + 0.6 * X.noise() * X.env(a - 0.03, a, a + 0.02, a + 0.05)
    voice = X.band(v, 600, 850) * 1.0 + X.band(v, 1050, 1350) * 0.6 + X.band(v, 2400, 2800) * 0.25
    X.add(X.stereo(voice, 300), 0.5 * gain)


# 999 slides in: squelchy hops, cooing
for f in range(ENTER + 6, ARRIVE, 8): squish(sec(f), 0.5, -0.1)
gurgle(sec(ARRIVE - 10), 1.3, 1.0)
# the flick, Dismantle, the halves quivering, the merge (a wet pop)
X.whoosh(sec(FLICK), 0.25, 1500, 6000, 0.4)
X.slash(sec(SLASH), 1.0, -0.3); X.slash(sec(SLASH + 1), 0.9, 0.3); X.boom(sec(SLASH), 90, 0.4, 0.7)
X.add(X.band(X.noise(), 4000, 12000) * X.decay(sec(SLASH), 0.05, 0.001), 0.8)
for k in range(8): squish(sec(SLASH + 10 + k * 4), 0.35, (-0.5, 0.5)[k % 2])
gurgle(sec(SLASH + 18), 1.0, 0.7, 1.3, -0.4); gurgle(sec(SLASH + 22), 1.0, 0.7, 1.4, 0.4)
squish(sec(MERGE), 1.4); X.add(X.osc(np.maximum(200, 900 - 3000 * np.maximum(t - sec(MERGE), 0))) * X.decay(sec(MERGE), 0.08), 0.25)
gurgle(sec(MERGE + 4), 1.0, 1.2, 1.2)
# a silly bouncy plucked tune from the merge to the end (the drone is gone)
notes = [67, 71, 74, 79, 74, 71, 72, 76, 79, 84, 79, 76, 74, 78, 81, 86]
k, f = 0, MERGE + 10
while f < END - 10:
    fr = 440 * 2 ** ((notes[k % len(notes)] - 69) / 12)
    X.add(X.stereo((X.osc(fr) + 0.3 * X.osc(fr * 2)) * X.decay(sec(f), 0.25, 0.003), 500), 0.05)
    if k % 4 == 0: X.add(X.osc(fr / 4) * X.decay(sec(f), 0.2, 0.003), 0.06)
    k += 1; f += 9
# the leap and landing on him
X.whoosh(sec(LEAP), sec(LAND - LEAP), 300, 1800, 0.5); squish(sec(LAND), 1.6); X.boom(sec(LAND), 70, 0.4, 0.7)
X.add(X.band(X.noise(), 300, 3000) * X.decay(sec(LAND + 2), 0.15), 0.3)   # 'oof'
# tickling: squishes, cooing, and the King of Curses losing it
for k in range(40): squish(sec(TICKLE0 + 4 + k * 3.8), 0.28, X.rng.uniform(-0.5, 0.5))
for a, n, g in ((TICKLE0 + 8, 6, 0.8), (TICKLE0 + 40, 9, 1.0), (TICKLE0 + 80, 12, 1.1), (TICKLE0 + 125, 8, 1.0)):
    laugh(sec(a), n, 0.15, 150 + 10 * (n % 3), g)
for a in (TICKLE0 + 20, TICKLE0 + 70, TICKLE0 + 110): gurgle(sec(a), 1.1, 1.0, 1.25)
# he gets up (cloth, steps); it hops up onto his head
X.add(X.band(X.noise(), 400, 3000) * X.env(sec(GETUP), sec(GETUP + 6), sec(GETUP + 30), sec(GETUP + 40)), 0.12)
X.step(sec(GETUP + 34), 0.35, 0.0); X.step(sec(GETUP + 42), 0.3, 0.0)
X.whoosh(sec(HOP), sec(HAT - HOP), 400, 1500, 0.35); squish(sec(HAT), 1.2); gurgle(sec(HAT + 4), 1.4, 1.1, 1.35)
# a long exasperated sigh (breath noise, falling)
X.add(X.sweep(X.noise(), 1400, 500, q=2) * X.env(sec(HAT + 30), sec(HAT + 36), sec(HAT + 60), sec(HAT + 75)), 0.15)
for f in range(LEAVE + 14, END, 16): X.step(sec(f), 0.32, 0.0)
gurgle(sec(LEAVE + 30), 1.2, 0.9, 1.4)
X.save(sys.argv[1] if len(sys.argv) > 1 else "sukuna_vs_999.wav", fade=0.3)
