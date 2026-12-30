"""Narration + sound design for the 3D SCP-023 episode. Usage (from the kit3d dir): python scp023/build_audio.py ../kit
Recorded CC0 sounds (OpenGameArt "100 CC0 SFX" and "80 CC0 creature SFX" in /home/user/sfx_cc0), loudness-normalised (about -16 LUFS, peaks under -1.5 dBTP)."""
import os, subprocess, sys
sys.path.insert(0, sys.argv[1])
import librosa
import numpy as np
from ll_audio import W, build

SR = 24000
SFX = "/home/user/sfx_cc0"
SW = "swish/swishes/swish-12.wav"
_cache = {}


def smp(name, lp=0, rate=1.0):
    k = (name, lp, rate)
    if k not in _cache:
        y, _ = librosa.load(os.path.join(SFX, name), sr=int(SR / rate), mono=True)
        if lp: y = np.convolve(y, np.ones(lp) / lp, "same")
        _cache[k] = y / (np.abs(y).max() + 1e-9)
    return _cache[k]


def put(m, name, at, g=1.0, lp=0, rate=1.0):
    m.add(smp(name, lp, rate), at, g)


def design(m, tl):
    L = tl["lines"]
    S = lambda i: L[i]["start"] - .05  # noqa: E731
    end = L["11"]["end"]
    noth, die, fam, ins, burn = W(tl, "03", "nothing"), W(tl, "04", "die"), W(tl, "05", "family"), W(tl, "06", "inside"), W(tl, "07", "burn")
    but, refl, tonight, fam2 = W(tl, "09", "but"), W(tl, "09", "reflection"), W(tl, "10", "tonight"), W(tl, "11", "family")
    # cold open: the eyes flare, a low growl
    m.sting(.1, .55); m.boom(.12, .5); put(m, "creature/monster_02.ogg", .15, .12, lp=3, rate=.75); m.drone(0, S("02"), .9)
    # it walks past: heavy paws, a humming corridor
    m.hum(m.mask(S("02"), S("04")), .4); m.steps(S("02") + .1, S("03") - .1, step=.4, amp=.12, accel=1.0, g=.5); put(m, "creature/breath.ogg", S("02") + .9, .06, lp=3, rate=.7)
    # eye contact... and nothing: everything lets go
    m.sting(S("03"), .7); m.drone(S("03"), noth, 1.1); m.heartbeat(S("03") + .2, noth - .1, .8, .5)
    m.steps(noth + .2, S("04"), step=.45, amp=.08, accel=1.0, g=.35)
    # the year ticks by faster and faster, then stops
    k, gap = S("04") + .05, .2
    while k < die - .08:
        put(m, "sfx100/switch_01.ogg", k, .06, lp=2); k += gap; gap = max(.075, gap * .93)
    m.drone(S("04"), die, .8); m.sting(die, .6); m.boom(die, .8); put(m, "creature/hurt_02.ogg", die + .05, .07, lp=2); put(m, "sfx100/slam_03.ogg", die + .75, .07, lp=4, rate=.7)
    # the light hops over the family and stops
    for i in range(int((fam - S("05")) * 7) + 1): put(m, "sfx100/switch_02.ogg", S("05") + i / 7, .07, lp=2)
    m.boom(fam + .1, .7); m.sting(fam + .1, .45); put(m, "sfx100/slam_03.ogg", fam + .85, .06, lp=4, rate=.7)
    # autopsy: a cold hum, the scanner, crackling embers
    m.hum(m.mask(S("06"), S("07")), .8); m.flicker(ins - .15, 1.1, .35); m.sting(ins + .1, .5); m.drone(ins, S("07"), 1.0)
    m.add(crackle(m, S("07") - ins), ins, .10)
    # rubber plugs burning through
    m.drone(S("07"), S("08"), .9); put(m, "creature/monster_02.ogg", S("07") + .3, .08, lp=3, rate=.7); m.add(crackle(m, S("08") - burn + .9), burn - .9, .14)
    # changing one: heartbeat, its breath
    m.heartbeat(S("08"), but, .8, .55); put(m, "creature/breath.ogg", S("08") + .2, .08, lp=3, rate=.7); m.hum(m.mask(S("08"), but), .3)
    # the puddle
    put(m, "sfx100/plop_01.ogg", but - .05, .09, lp=2); m.drone(but, S("10"), 1.2); m.sting(refl - .1, .75); m.boom(refl - .1, .6)
    # the last day
    m.hum(m.mask(S("10"), end), .4)
    for i in range(int(tonight - S("10")) * 2 + 2): put(m, "sfx100/switch_01.ogg", S("10") + .1 + i * .5, .05, lp=3)
    m.boom(tonight, .5); m.heartbeat(S("11"), fam2, .9, .55); m.drone(S("11"), end + .5, 1.0)
    m.add(crackle(m, end + .45 - fam2 + .4), fam2 - .4, .16); m.sting(fam2, .7); m.boom(fam2, .6)


def crackle(m, dur):
    """fire: a soft rumble with random ticks, faded at both ends"""
    n = max(int(max(dur, .3) * SR), 10); y = m.noise(n, 40) * 1.2
    for _ in range(int(n / SR * 22)):
        i, w = m.rng.integers(0, n - 1), int(m.rng.integers(40, 260)); w = min(w, n - i)
        y[i:i + w] += m.noise(w, 2) * np.exp(-np.arange(w) / (w / 4)) * m.rng.uniform(.3, 1.4)
    e = np.minimum(1, np.arange(n) / (.2 * SR)) * np.minimum(1, np.arange(n)[::-1] / (.12 * SR))
    return y * e


ids = ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11"]
gaps = dict(zip(ids, [0.5, 0.45, 0.5, 0.5, 0.4, 0.5, 0.45, 0.4, 0.5, 0.6, 0.5]))
build("scp023", gaps, ["Based on SCP-023 by Pig_catapult", "scp-wiki.wikidot.com/scp-023  ·  CC BY-SA 3.0"], design, tail=1.4, card_pad=0.8)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "scp023/audio.wav", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-ar", str(SR), "scp023/audio_n.wav"], check=True)
os.replace("scp023/audio_n.wav", "scp023/audio.wav")
