"""Narration + sound design for the 3D SCP-035 episode. Usage (from the kit dir): python scp035/build_audio.py <ll kit dir>
Recorded CC0 sounds (OpenGameArt packs in /home/user/sfx_cc0), quiet and loudness-normalised (about -16 LUFS, peaks under -1.5 dBTP).
The mask's own lines (05m, 06m, 08m) are in script.json, so they get captions and timings like the narration."""
import os, subprocess, sys
sys.path.insert(0, sys.argv[1])
import librosa
import numpy as np
from ll_audio import W, build

SR = 24000
SFX = "/home/user/sfx_cc0"
rng = np.random.default_rng(35)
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


def drip(m, at, g=1.0):
    """a thick drop landing in the sludge"""
    put(m, f"sfx100/plop_0{rng.integers(1, 3)}.ogg", at, .07 * g, lp=4, rate=1.5 + .3 * rng.random())


def drips(m, a, b, every=1.3, g=1.0):
    t = a
    while t < b: drip(m, t, g); t += every * (.7 + .6 * rng.random())


def sizzle(m, at, g=1.0):
    """sludge eating into steel: a wet hiss and a low metal groan"""
    put(m, "creature/spit_02.ogg", at, .1 * g, lp=3, rate=1.4)
    put(m, "sfx100/metal_07.ogg", at + .15, .06 * g, lp=10, rate=2.2)


def mop(m, a, b, g=1.0):
    """the mop swishing over a wet floor"""
    t, k = a, 0
    while t < b:
        put(m, f"swish/swishes/swish-{1 + k % 6}.wav", t, .05 * g, lp=12, rate=1.6)
        put(m, "sfx100/splash_01.ogg", t + .05, .02 * g, lp=8, rate=1.3); t += 1.3; k += 1


def design(m, tl):
    L = tl["lines"]
    end = L["08m"]["end"]
    porcelain, crying = W(tl, "02", "porcelain"), W(tl, "02", "crying")
    melts, rots = W(tl, "03", "melts"), W(tl, "04", "rots")
    opened, guard = W(tl, "07", "open"), W(tl, "07", "guard")
    walked, smiling, face = W(tl, "08", "walked"), W(tl, "08", "smiling"), W(tl, "08", "face")
    # cold open: its hand reaching for him, a drone, his heart
    m.sting(0.05, .6); m.drone(0, end + 1.5, .55); m.heartbeat(0, L["02"]["start"], 1.2, .5); drips(m, .4, L["02"]["start"], 1.0, 1.2)
    # containment: the hum, slow drips into the sludge, a porcelain tick
    m.hum(m.mask(L["02"]["start"], opened - .3), .45)
    put(m, "sfx100/dishes_02.ogg", porcelain - .05, .05, lp=2, rate=1.3)
    drips(m, L["02"]["start"] + .3, L["04"]["start"], 1.4)
    sizzle(m, melts - .1, 1.0); sizzle(m, melts + .9, .6)
    # the host: rotting, still walking (slow dragging steps, a low groan)
    m.steps(L["04"]["start"] + .2, L["05"]["start"] - .2, step=.75, amp=.16, accel=1.0, g=.8)
    put(m, "creature/monster_04.ogg", rots - .2, .08, lp=10, rate=.55)
    # mopping in front of the case
    mop(m, L["05"]["start"], L["05m"]["start"] + .2)
    drips(m, L["05"]["start"], L["07"]["start"], 1.6, .8)
    # it speaks: his heart starts to race
    m.heartbeat(L["05m"]["start"], L["07"]["start"], .9, .5)
    # the next day: the room lights out, the case standing open
    m.clunk(opened - .35, .8); m.flicker(opened - .55, .4, .4)
    put(m, "sfx100/door_open.ogg", opened, .08, lp=6, rate=1.4)
    put(m, "sfx100/glass_03.ogg", guard + .1, .04, lp=3, rate=1.2)
    m.heartbeat(L["07"]["start"], end, 1.0, .6)
    # he walks in: dragging steps, the sludge dripping with every one
    m.steps(walked - .2, L["08m"]["start"] - .1, step=.6, amp=.22, accel=.96, g=1.0)
    drips(m, walked, end, .8, 1.1)
    put(m, "creature/breath.ogg", smiling, .12, lp=6, rate=.8)
    m.sting(face + .1, .5)
    m.sting(end + .05, .7); m.boom(end + .1, .6)


ids = ["01", "02", "03", "04", "05", "05m", "06", "06m", "07", "08", "08m"]
gaps = dict(zip(ids, [0.8, 0.45, 0.4, 0.4, 0.45, 0.45, 0.45, 0.4, 0.55, 0.45, 0.35]))
build("scp035", gaps, ["Based on SCP-035 from the SCP Wiki", "scp-wiki.wikidot.com/scp-035  ·  CC BY-SA 3.0"], design, tail=1.4, card_pad=0.5)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "scp035/audio.wav", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-ar", str(SR), "scp035/audio_n.wav"], check=True)
os.replace("scp035/audio_n.wav", "scp035/audio.wav")
