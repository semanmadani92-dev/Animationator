"""Narration + sound design for the 3D SCP-280 episode. Usage (from the kit3d dir): python scp280/build_audio.py ../kit
Recorded CC0 sounds (OpenGameArt "100 CC0 SFX", "80 CC0 creature SFX", "13 swishes" in /home/user/sfx_cc0), loudness-normalised (about -16 LUFS)."""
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


def glide(m, a, b, g=.1):
    """its movement: a soft airy hiss that swells and fades (no footsteps: it has no feet)"""
    n = int((b - a) * SR); k = np.arange(n) / n
    y = (m.noise(n, 14) * 1.6 + m.noise(n, 60) * 2.5) * np.sin(np.pi * k) ** .7 * (.75 + .25 * np.sin(2 * np.pi * 1.6 * np.arange(n) / SR))
    m.add(y, a, g)


def click(m, at, g=.14):
    put(m, "sfx100/switch_01.ogg", at, g, lp=2)


def design(m, tl):
    L = tl["lines"]
    S = lambda i: L[i]["start"] - .05  # noqa: E731
    end = L["11"]["end"]
    # cold open: the eyes, then they shut
    m.sting(.06, .6); m.boom(.08, .5); m.drone(0, S("02"), 1.0); click(m, L["01"]["end"], .1); m.boom(L["01"]["end"], .6)
    # corridor: a hum and its glide
    m.hum(m.mask(S("02"), S("03")), .45); glide(m, S("02"), S("03") + .1, .16); put(m, "creature/breath.ogg", W(tl, "02", "long") - .1, .06, lp=4, rate=.6)
    # the coat that is not a coat
    a = W(tl, "03", "always"); m.hum(m.mask(S("03"), a - .5), .3); m.sting(a - .5, .5); glide(m, a - .5, S("04"), .2); m.drone(a - .5, S("04"), 1.0)
    # 14 cm: heartbeat, silence, the grab
    g = W(tl, "04", "tears"); m.heartbeat(S("04") + .1, g - .2, .7, .6); m.drone(S("04"), g, 1.0); m.sting(g, .7); m.boom(g, .8); put(m, "sfx100/slam_03.ogg", g + .02, .1, lp=3, rate=.7)
    for i in range(3): put(m, SW, g + .12 + i * .21, .09, lp=2, rate=.8)
    # flashlight
    o = W(tl, "05", "light") - .1; m.hum(m.mask(S("05"), S("06")), .3); click(m, o, .2); put(m, SW, o + .08, .1, lp=3, rate=.55); glide(m, o + .1, S("06"), .22)
    # eyes open; the moth
    e, f = W(tl, "06", "open") - .12, W(tl, "06", "fake"); m.sting(e, .55); m.boom(e, .45); m.drone(S("06"), S("07"), .7)
    for i in range(7): put(m, "sfx100/paper_01.ogg", f - .55 + i * .085, .035, lp=2, rate=1.6)
    # backing away
    glide(m, S("07"), S("08"), .24); m.hum(m.mask(S("07"), S("08")), .35)
    # all lights on, smoke, the other room
    w, v, t2 = W(tl, "08", "whole"), W(tl, "08", "vanishes"), W(tl, "08", "then") - .05
    for q in (w - .25, w + .05): put(m, "sfx100/switch_02.ogg", q, .2, lp=2); m.clunk(q, .3)
    m.hum(m.mask(w - .2, t2), .9); put(m, SW, v - .22, .13, lp=3, rate=.45); glide(m, v - .3, t2, .3); m.sting(t2 + .1, .5); m.drone(t2, S("09"), 1.1); glide(m, t2, S("09"), .18)
    # alone in its cell
    put(m, "sfx100/door_close_02.ogg", S("09"), .16, lp=2, rate=.75); m.steps(S("09") + .2, S("09") + 1.2, step=.45, amp=.1, accel=1.0, g=.45); m.heartbeat(S("09") + .6, S("10"), .95, .45)
    # found it
    x = W(tl, "10", "white"); m.hum(m.mask(S("10"), S("11")), .25); m.sting(x - .1, .45); m.drone(S("10"), S("11"), .6)
    # the light stutters, the eyes are gone
    h = W(tl, "11", "where") - .1; m.flicker(S("11"), .45, .7); click(m, S("11") + .02); m.heartbeat(h, end, .55, .75); m.drone(h - .2, end + .45, 1.3); glide(m, h, end + .45, .26)
    put(m, "creature/breath.ogg", h + .5, .09, lp=3, rate=.55); click(m, end + .42, .2); m.sting(end + .3, .6); m.boom(end + .42, .8)


ids = ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11"]
gaps = dict(zip(ids, [0.45, 0.55, 0.4, 0.45, 0.6, 0.4, 0.4, 0.4, 0.5, 0.45, 0.5]))
build("scp280", gaps, ["Based on SCP-280 by Dr Gears", "scp-wiki.wikidot.com/scp-280  ·  CC BY-SA 3.0"], design, tail=1.4, card_pad=0.8)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "scp280/audio.wav", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-ar", str(SR), "scp280/audio_n.wav"], check=True)
os.replace("scp280/audio_n.wav", "scp280/audio.wav")
