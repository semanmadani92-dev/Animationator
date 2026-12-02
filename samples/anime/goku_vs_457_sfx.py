"""Soundtrack for goku_vs_457.py (timings mirror it).   python3 goku_vs_457_sfx.py OUT.wav
A driving drum beat under the whole fight so there is never a quiet gap."""
import sys, numpy as np
import sfxlib as X
from sfxlib import sec

LAND, LUNGE, PUNCH1, HOOK = 60, 90, 100, 124
DASH, FLURRY0, FLURRY1, JUMPB, LANDB = 160, 176, 236, 236, 262
KCHARGE, FIRE, BEAM1, SPLIT = 262, 318, 372, 398
FIGHT0, LOOKUP, BURY, JUMPU, PUNCHM, GLAND = 418, 612, 652, 548, 592, 700
SPARK0, WALK0, CROUCH, BLOW, OUTF, STAND, NOD, LEAVE, END = 744, 772, 812, 846, 866, 884, 900, 930, 990
PUNCHES = [PUNCH1] + list(range(FLURRY0 + 6, FLURRY1 - 4, 7))
TWIN_HITS = list(range(FIGHT0 + 14, LOOKUP - 4, 15))
AV0, AV1 = PUNCHM + 8, BURY + 6
X.init(sec(END + 1), seed=457)
t = X.t
# cold mountain wind the whole way through
X.add(X.stereo(X.sweep(X.noise(), 350 + 250 * np.sin(2 * np.pi * 0.17 * t), None, q=4), 3000), 0.16)


def fire_bed(a, b, gain=1.0, size=lambda t: 1.0):
    """a living fire: low roar plus crackle, louder as it grows"""
    e = X.env(a, a + 0.3, b - 0.2, b) * size(t)
    X.add(X.stereo(X.band(X.noise(), 30, 500) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.9 * t)), 1100) * e, 0.5 * gain)
    X.add(X.stereo(X.crackle(90 * e, 900, 7000), 700), 0.6 * gain)


def whump(t0, gain=1.0):
    """a fireball blooming"""
    X.add(X.band(X.noise(), 40, 900) * X.env(t0, t0 + 0.08, t0 + 0.12, t0 + 0.7), 0.9 * gain)
    X.boom(t0, 70, 0.5, 0.6 * gain)


def sizzle(a, b, gain=1.0):
    X.add(X.stereo(X.band(X.noise(), 3500, 12000)) * X.env(a, a + 0.05, b - 0.3, b), 0.25 * gain)


def crunch(t0, gain=0.35):
    """a footstep in snow"""
    X.add(X.crackle(2500 * X.decay(t0, 0.06), 1500, 9000), gain); X.step(t0, gain * 0.6)


def kick(t0, gain=1.0):
    X.add(X.osc(np.maximum(42, 150 * np.exp(-np.maximum(t - t0, 0) * 22))) * X.decay(t0, 0.18), 0.55 * gain)


def tom(t0, f=90, gain=1.0):
    X.add(X.osc(f * (1 + 0.5 * np.exp(-np.maximum(t - t0, 0) * 30))) * X.decay(t0, 0.25), 0.3 * gain)
    X.add(X.band(X.noise(), 200, 2000) * X.decay(t0, 0.03), 0.15 * gain)


# ---------------------------------------------------------------- the beat (taiko + pulse): calm walk-in, driving fight, a breath for the candle
def beat(a, b, step=15, fill=False, gain=1.0):
    k = 0
    for f in range(a, b, step):
        kick(sec(f), gain if k % 2 == 0 else 0.6 * gain)
        if fill and k % 4 == 3: tom(sec(f + step / 2), 70, 0.8 * gain); tom(sec(f + step * 0.75), 110, 0.6 * gain)
        k += 1
beat(0, LAND, 15, False, 0.7)
beat(LAND, SPLIT, 10, True, 1.0)                 # 180 bpm through the fight
beat(SPLIT, BURY, 10, True, 1.1)
beat(BURY + 10, SPARK0 - 10, 15, False, 0.6)
beat(NOD, END - 10, 15, True, 0.7)
X.drone(0, sec(BURY + 20), 41, 0.14)
X.drone(sec(STAND), sec(END), 49, 0.1)

# ---------------------------------------------------------------- SCP-457
size = lambda tt: 0.6 + 0.4 * X.smooth((tt - sec(FLURRY0)) / 3) + 0.6 * X.smooth((tt - sec(FIRE)) / 2)
fire_bed(0, sec(SPLIT), 1.0, size)
for f in range(4, LUNGE, 14): crunch(sec(f), 0.25); sizzle(sec(f), sec(f) + 0.5, 0.5)      # snow hissing under its feet
X.drone(sec(SPLIT), sec(BURY), 33, 0.2); fire_bed(sec(SPLIT), sec(BURY), 1.4)
# Goku drops in
X.whoosh(sec(LAND - 22), sec(22), 300, 3000, 0.5); X.boom(sec(LAND), 90, 0.5, 1.0); crunch(sec(LAND), 0.8)
X.whoosh(sec(LUNGE - 4), 0.3, 400, 2500, 0.5)
# every hit: a punch through fire = whoosh + flare
for k, h in enumerate(PUNCHES):
    X.hit(sec(h), 1.0 if k == 0 else 0.6, (-0.3, 0.3)[k % 2]); whump(sec(h) + 0.01, 0.9 if k == 0 else 0.5)
sizzle(sec(PUNCH1 + 4), sec(PUNCH1 + 22), 1.2)                      # his hand smoking
X.whoosh(sec(HOOK - 8), 0.25, 600, 4000, 0.5); X.hit(sec(HOOK), 1.4); X.boom(sec(HOOK), 100, 0.6, 1.0)
X.add(X.stereo(X.band(X.noise(), 500, 4000)) * X.env(sec(HOOK + 2), sec(HOOK + 6), sec(DASH - 18), sec(DASH - 10)), 0.25)    # sliding on snow
X.whoosh(sec(DASH), sec(FLURRY0 - DASH), 400, 3000, 0.5)
# it roars and Goku flips away
X.add(X.stereo(X.sweep(X.noise(), 300, 1400, q=3) * X.env(sec(JUMPB - 4), sec(JUMPB + 4), sec(JUMPB + 30), sec(JUMPB + 44)), 1300), 0.8)
X.boom(sec(JUMPB), 50, 1.0, 0.8)
X.whoosh(sec(JUMPB), sec(LANDB - JUMPB), 500, 2000, 0.4); crunch(sec(LANDB), 0.6)
# Kamehameha: charge whine, blast, beam roar... being swallowed (the fire gets louder, not quieter)
ch = X.env(sec(KCHARGE), sec(FIRE) - 0.05, sec(FIRE), sec(FIRE) + 0.02)
X.add(X.stereo(X.osc(300 * (1 + 3 * X.smooth((t - sec(KCHARGE)) / sec(FIRE - KCHARGE)))) * ch, 600), 0.1)
X.add(X.stereo(X.crackle(120 * ch, 4000)), 0.4)
X.boom(sec(FIRE), 70, 1.4, 1.3)
beam = X.env(sec(FIRE), sec(FIRE) + 0.05, sec(BEAM1 - 8), sec(BEAM1 + 2))
X.add(X.stereo(X.band(X.noise(), 0, 1500)) * beam, 0.8)
X.add(X.stereo(X.sweep(X.noise(), 900 + 300 * np.sin(2 * np.pi * 4 * t), None, q=1.5)) * beam, 0.4)
swell = X.env(sec(FIRE + 6), sec(SPLIT - 2), sec(SPLIT), sec(SPLIT) + 0.05)
X.add(X.stereo(X.band(X.osc(55 * (1 + X.smooth((t - sec(FIRE)) / sec(SPLIT - FIRE))), "saw"), 0, 600) * swell, 900), 0.25)
# the split: a huge whoomp, then two fires fighting
whump(sec(SPLIT), 2.0); X.boom(sec(SPLIT), 45, 1.5, 1.3)
X.add(X.stereo(X.band(X.noise(), 3000, 12000)) * X.decay(sec(SPLIT), 0.6), 0.4)
for k, h in enumerate(TWIN_HITS):
    X.whoosh(sec(h - 6), 0.2, 500, 3000, 0.35, (-0.5, 0.5)[k % 2]); X.hit(sec(h), 0.9, (-0.4, 0.4)[k % 2]); whump(sec(h), 0.7)
# Goku leaps up the mountain; the punch; the avalanche
X.whoosh(sec(JUMPU), sec(PUNCHM - JUMPU), 300, 2400, 0.5)
X.hit(sec(PUNCHM), 1.6); X.boom(sec(PUNCHM), 60, 1.2, 1.4)
X.add(X.stereo(X.crackle(900 * X.decay(sec(PUNCHM) + 0.1, 0.8), 400, 5000)), 0.7)            # the snow cracking
av = X.env(sec(AV0), sec(AV0 + 25), sec(BURY), sec(BURY + 40))
X.add(X.stereo(X.band(X.noise(), 20, 300), 2200) * av, 1.4)                                     # the rumble
X.add(X.stereo(X.band(X.noise(), 400, 3000), 1500) * av, 0.35)
X.whoosh(sec(PUNCHM + 6), sec(GLAND - PUNCHM - 6), 2000, 300, 0.35)
X.boom(sec(BURY), 40, 1.8, 1.6); X.add(X.stereo(X.band(X.noise(), 2500, 11000)) * X.env(sec(BURY), sec(BURY) + 0.05, sec(BURY + 30), sec(BURY + 80)), 0.45)   # steam
X.boom(sec(GLAND), 80, 0.5, 0.8); crunch(sec(GLAND), 0.7)
# the tiny flame: a little pop, a cheeky crackle; steps; the blow (breath noise), a 'pfft' and a wisp
X.add(X.osc(1400 * np.exp(-np.maximum(t - sec(SPARK0), 0) * 8)) * X.decay(sec(SPARK0), 0.12), 0.12)
X.add(X.stereo(X.crackle(14 * X.env(sec(SPARK0), sec(SPARK0 + 6), sec(OUTF - 4), sec(OUTF)), 2500, 9000)), 0.5)
for f in range(WALK0 + 4, CROUCH, 13): crunch(sec(f), 0.4)
X.add(X.band(X.noise(), 300, 3500) * X.env(sec(BLOW - 2), sec(BLOW + 2), sec(BLOW + 16), sec(BLOW + 24)), 0.35)
X.add(X.band(X.noise(), 1500, 6000) * X.decay(sec(OUTF), 0.08), 0.2)
X.add(X.osc(880) * X.decay(sec(OUTF + 8), 0.5), 0.05); X.add(X.osc(1320) * X.decay(sec(OUTF + 14), 0.6), 0.05)   # ding!
for f in range(LEAVE + 4, END, 14): crunch(sec(f), 0.35)
X.save(sys.argv[1] if len(sys.argv) > 1 else "goku_vs_457.wav", fade=0.4)
