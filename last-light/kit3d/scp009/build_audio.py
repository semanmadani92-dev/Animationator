"""Narration + sound design for the 3D SCP-009 episode. Usage (from the kit3d dir): python scp009/build_audio.py ../kit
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


def freeze(m, at, g=1.0):
    """ice forming: a glassy crackle, a few tinkles"""
    put(m, "sfx100/glass_02.ogg", at, .05 * g, lp=2, rate=1.3); m.crack(at + .05, .35 * g)
    for k in range(3): put(m, "sfx100/glass_04.ogg", at + .15 + k * .14, .02 * g, lp=2, rate=1.8 + .2 * k)


def drip(m, at, g=1.0):
    put(m, "sfx100/plop_01.ogg", at, .06 * g, lp=2, rate=1.3)


def design(m, tl):
    L = tl["lines"]
    end = L["10"]["end"]
    red, warm, frz = W(tl, "02", "red"), W(tl, "03", "warm"), W(tl, "03", "freezes")
    melt, zero = W(tl, "04", "melts"), W(tl, "04", "zero")
    touch, more = W(tl, "05", "touches"), W(tl, "05", "more")
    tea, sea, blood = W(tl, "06", "tea"), W(tl, "06", "seawater"), W(tl, "06", "blood")
    down = W(tl, "07", "down")
    drop, wrist, warm2 = W(tl, "08", "drop"), W(tl, "08", "wrist"), W(tl, "08", "warm")
    frost = W(tl, "09", "frosting")
    loop = W(tl, "10", "mostly") - .1
    # cold open: his hand, ice cracking, a sting, a drone and his heart
    m.sting(0.05, .6); m.drone(0, end + 1.5, .5); m.heartbeat(0, L["02"]["start"], 1.2, .45); freeze(m, .1, 1.0)
    # the chamber: cooler hum all the way, liquid sloshing in the tank
    m.hum(m.mask(L["02"]["start"], L["07"]["start"]), .3)
    put(m, "sfx100/splash_02.ogg", L["02"]["start"] + .2, .025, lp=8, rate=.7); m.boom(red, .2)
    # heated: plate ticks, it freezes; cooled: a hiss, it melts
    put(m, "sfx100/switch_01.ogg", warm - .15, .05, rate=1.2); freeze(m, frz, 1.0)
    put(m, "sfx100/noise_02.ogg", L["04"]["start"], .025, lp=6, rate=.8); put(m, "sfx100/splash_01.ogg", melt, .03, lp=6, rate=1.4)
    put(m, "sfx100/bell_02.ogg", zero, .02, lp=2, rate=2.2)
    # one drop into the puddle; it spreads, then grows up into ice
    drip(m, touch - .02); m.boom(touch, .2); freeze(m, more, 1.2)
    # tea, seawater, blood: each one freezes on its word
    for w in (tea, sea, blood): freeze(m, w, .9)
    # rounds: steps, the coolers, then cooler three dies (a clunk, the fan winds down, an alarm)
    m.steps(L["07"]["start"] + .1, down - .2, step=.5, amp=.16, accel=1.0, g=.7)
    m.clunk(down - .1, .6); put(m, "sfx100/machine_03.ogg", down - .05, .03, lp=6, rate=.6)
    t = down + .2
    while t < L["10"]["start"]:
        put(m, "sfx100/bell_03.ogg", t, .012, lp=3, rate=1.6); t += 1.0
    # the drop: a bead swells on the pipe, falls, lands on his wrist; it's warm
    drip(m, wrist - .02, 1.2); m.sting(wrist, .55); m.heartbeat(wrist, L["10"]["start"], 1.4, .55)
    # frosting over: ice crackling up his fingers
    for k in range(5): freeze(m, frost - .3 + k * .45, .6 + .1 * k)
    # loop to the cold open
    m.sting(loop, .6); freeze(m, loop + .05, 1.0)
    m.sting(end + .05, .7); m.boom(end + .1, .5)


ids = ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10"]
gaps = dict(zip(ids, [0.8, 0.45, 0.4, 0.4, 0.45, 0.4, 0.45, 0.45, 0.4, 0.45]))
build("scp009", gaps, ["Based on SCP-009 by Chameleon X", "scp-wiki.wikidot.com/scp-009  ·  CC BY-SA 3.0"], design, tail=1.4, card_pad=0.5)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "scp009/audio.wav", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-ar", str(SR), "scp009/audio_n.wav"], check=True)
os.replace("scp009/audio_n.wav", "scp009/audio.wav")
