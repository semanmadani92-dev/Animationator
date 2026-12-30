"""Narration + sound design for the 3D SCP-006 episode. Usage (from the kit3d dir): python scp006/build_audio.py ../kit
Recorded CC0 sounds (OpenGameArt "100 CC0 SFX" in /home/user/sfx_cc0/sfx100), loudness-normalised (about -16 LUFS, peaks under -1.5 dBTP)."""
import os, subprocess, sys
sys.path.insert(0, sys.argv[1])
import librosa
import numpy as np
from ll_audio import W, build

SR = 24000
SFX = "/home/user/sfx_cc0"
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
    put(m, "sfx100/plop_01.ogg", at, .05 * g, lp=2, rate=1.4)


def fire(m, a, b, g=1.0):
    """incinerator: a low roar and crackles"""
    m.wind(a, b, .5 * g)
    t = a
    while t < b:
        put(m, "sfx100/noise_01.ogg", t, .012 * g, lp=3, rate=1.6 + (t * 7 % 1) * .6); t += .23 + (t * 13 % 1) * .2


def shimmer(m, at, g=1.0):
    for k in range(3): put(m, "sfx100/glass_04.ogg", at + k * .09, .02 * g, lp=2, rate=2.2 + .3 * k)


def design(m, tl):
    L = tl["lines"]
    end = L["10"]["end"]
    fake = W(tl, "02", "fake")
    cuts, sick, dna = W(tl, "03", "cuts"), W(tl, "03", "sickness"), W(tl, "03", "dna")
    sealed = W(tl, "04", "sealed")
    dunk, leaks = W(tl, "05", "dunked"), W(tl, "05", "leaks")
    tore = W(tl, "06", "tore")
    closed, secs = W(tl, "07", "closed"), W(tl, "07", "seconds")
    toxic, evac = W(tl, "08", "toxic"), W(tl, "08", "evacuate")
    know = W(tl, "09", "know")
    burned = W(tl, "10", "burned")
    loop = W(tl, "10", "never") - .1
    # cold open: his bare hand dripping, the incinerator roaring behind him
    m.sting(0.05, .6); m.drone(0, end + 1.5, .45); m.heartbeat(0, L["02"]["start"], 1.2, .4); fire(m, 0, L["02"]["start"], .8)
    for k in range(4): drip(m, .3 + k * .45)
    # the plant: machinery hum; the spring bubbling under it
    m.hum(m.mask(L["02"]["start"], toxic), .28)
    put(m, "sfx100/machine_01.ogg", L["02"]["start"] + .1, .02, lp=8, rate=.6); m.boom(fake, .15)
    for k in range(6): put(m, "sfx100/splash_02.ogg", L["03"]["start"] - .3 + k * .8, .012, lp=10, rate=.6 + .05 * k)
    for w in (cuts, sick, dna): shimmer(m, w, 1.0)
    # the suit: steps, a seal hiss
    m.steps(L["04"]["start"] + .1, L["04"]["start"] + 1.4, step=.5, amp=.14, accel=1.0, g=.6)
    put(m, "sfx100/noise_02.ogg", sealed, .02, lp=6, rate=.9)
    # leak test: arm into the water, no bubbles, a pass beep
    put(m, "sfx100/splash_01.ogg", dunk, .04, lp=4, rate=.9); put(m, "sfx100/bell_02.ogg", leaks + .1, .025, lp=2, rate=2.0)
    # the tear: a rip, a splash, a sting
    put(m, "sfx100/paper_02.ogg", tore - .05, .06, lp=2, rate=.8); put(m, "sfx100/splash_02.ogg", tore + .05, .05, lp=3, rate=1.1); m.sting(tore, .55)
    m.heartbeat(tore, L["10"]["start"], 1.3, .5)
    # the cut closing
    for k in range(4): shimmer(m, closed + k * .3, .8)
    drip(m, closed - .3); drip(m, secs)
    # the alarm and the announcement
    m.boom(toxic - .1, .35); m.flicker(toxic - .1, .6, .5)
    t = toxic - .1
    while t < loop:
        put(m, "sfx100/bell_03.ogg", t, .014, lp=3, rate=1.4); t += .8
    put(m, "sfx100/slam_03.ogg", know, .05, lp=3, rate=.8)
    # the incinerator hatch opens
    put(m, "sfx100/door_open.ogg", burned - .4, .05, lp=4, rate=.7); m.clunk(burned - .4, .5); m.boom(burned, .3)
    fire(m, burned - .1, end + 1.0, 1.0)
    # loop to the cold open
    m.sting(loop, .6)
    for k in range(3): drip(m, loop + .3 + k * .5)
    m.sting(end + .05, .7); m.boom(end + .1, .5)


ids = ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10"]
gaps = dict(zip(ids, [0.8, 0.45, 0.4, 0.4, 0.4, 0.45, 0.4, 0.45, 0.4, 0.45]))
build("scp006", gaps, ["Based on SCP-006 (author unknown; rewrites by Epic Phail Spy, Proxtown)", "scp-wiki.wikidot.com/scp-006  ·  CC BY-SA 3.0"], design, tail=1.4, card_pad=0.5)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "scp006/audio.wav", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-ar", str(SR), "scp006/audio_n.wav"], check=True)
os.replace("scp006/audio_n.wav", "scp006/audio.wav")
