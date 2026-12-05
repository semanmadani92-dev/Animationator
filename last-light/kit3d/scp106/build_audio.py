"""Narration + sound design for the 3D SCP-106 episode. Usage (from the kit dir): python scp106/build_audio.py <ll kit dir>
Uses recorded CC0 sounds (OpenGameArt packs in ~/sfx_cc0) instead of harsh synth noise, and is loudness-normalised
afterwards (about -16 LUFS, peaks under -1.5 dBTP) so it is not louder than the rest of a feed."""
import os, subprocess, sys
sys.path.insert(0, sys.argv[1])
import librosa
import numpy as np
from ll_audio import W, build

SR = 24000
SFX = "/home/user/sfx_cc0"
rng = np.random.default_rng(106)
_cache = {}


def smp(name, lp=0, rate=1.0):
    """a CC0 sample, mono, normalised to peak 1; lp = moving-average low-pass width (muffles it); rate < 1 = lower/slower"""
    k = (name, lp, rate)
    if k not in _cache:
        y, _ = librosa.load(os.path.join(SFX, name), sr=int(SR / rate), mono=True)
        if lp: y = np.convolve(y, np.ones(lp) / lp, "same")
        _cache[k] = y / (np.abs(y).max() + 1e-9)
    return _cache[k]


def put(m, name, at, g=1.0, lp=0, rate=1.0):
    m.add(smp(name, lp, rate), at, g)


def goo(m, at, g=1.0):
    """wet black sludge: a muffled burble"""
    put(m, f"creature/burble_0{rng.integers(1, 3)}.ogg", at, .22 * g, lp=6, rate=.7)


def drip(m, at, g=1.0):
    put(m, f"sfx100/plop_0{rng.integers(1, 3)}.ogg", at, .12 * g, lp=3)


def groan(m, at, g=1.0):
    """steel bending, slowed right down"""
    put(m, f"sfx100/metal_{rng.integers(1, 13):02d}.ogg", at, .18 * g, lp=10, rate=.45)


def alarm(m, a, b, g=1.0):
    """a soft two-tone facility alarm (rounded sine, far away)"""
    n = int((b - a) * SR); th = np.arange(n) / SR
    f = np.where((th % 1.2) < .6, 660, 520)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * (.5 + .5 * np.sin(2 * np.pi * th / 1.2) ** 2)
    m.add(np.convolve(y, np.ones(12) / 12, "same") * np.minimum(1, th / .3) * np.minimum(1, (b - a - th) / .4) * .035 * g, a)


def design(m, tl):
    L = tl["lines"]
    end = L["08"]["end"]
    rot, steel, sinks = W(tl, "01", "rot"), W(tl, "03", "steel"), W(tl, "04", "sinks")
    red, out = W(tl, "05", "red"), W(tl, "05", "out")
    scream, wall, behind = W(tl, "07", "screamed"), W(tl, "08", "wall"), W(tl, "08", "behind")
    # cold open: a rotting cell, drips, the wall bubbling
    m.sting(0.05, .7); goo(m, .1, 1.2); m.drone(0, end + 1.5, .7)
    for k in range(14): drip(m, .4 + k * 1.1 + rng.uniform(0, .4), .8)
    goo(m, rot, 1.0)
    m.hum(m.mask(0, red), .5); m.heartbeat(L["02"]["start"], red, 1.1, .5)
    groan(m, steel - .1, 1.2); goo(m, steel + .5, .8)                      # through the steel door
    goo(m, sinks, 1.3); put(m, "sfx100/splash_01.ogg", sinks + .2, .1, lp=14, rate=.6)  # sinking into the floor
    # the lights go red: alarm, a door slam far away
    m.flicker(red - .1, .5, .4); alarm(m, red, L["07"]["start"], 1.0)
    put(m, "sfx100/slam_03.ogg", out, .25, lp=6, rate=.8); m.boom(out + .05, .5)
    m.heartbeat(L["06"]["start"], end, 1.0, .7)
    # the bait scream, echoing down the hall
    m.scream(scream + .1, 1.6, .5, far=True)
    # in the wall: a breath right behind him, the sludge, the sting
    put(m, "creature/breath.ogg", wall + .2, .18, lp=4, rate=.75); goo(m, wall + .4, 1.4)
    m.sting(behind, .8); m.boom(behind + .05, .7); groan(m, behind + .1, .8)
    goo(m, end + .3, 1.0)                                                     # back to the start


ids = [f"{i:02d}" for i in range(1, 9)]
gaps = dict(zip(ids, [0.9, 0.45, 0.4, 0.4, 0.45, 0.4, 0.4, 0.5]))
build("scp106", gaps, ["Based on SCP-106 from the SCP Wiki", "scp-wiki.wikidot.com/scp-106  ·  CC BY-SA 3.0"], design, tail=1.4, card_pad=0.45)
# loudness: about -16 LUFS integrated, true peak under -1.5 dB
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "scp106/audio.wav", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-ar", str(SR), "scp106/audio_n.wav"], check=True)
os.replace("scp106/audio_n.wav", "scp106/audio.wav")
