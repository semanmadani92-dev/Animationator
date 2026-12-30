"""Narration + sound design for the 3D SCP-1471 episode. Usage (from the kit dir): python scp1471/build_audio.py <ll kit dir>
Recorded CC0 sounds (OpenGameArt packs in /home/user/sfx_cc0), loudness-normalised (about -16 LUFS, peaks under -1.5 dBTP)."""
import os, subprocess, sys
sys.path.insert(0, sys.argv[1])
import librosa
import numpy as np
from ll_audio import W, build

SR = 24000
SFX = "/home/user/sfx_cc0"
rng = np.random.default_rng(1471)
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


def buzz(m, at, g=1.0):
    """a phone vibrating on a hard surface: two short rattles"""
    for k in range(2): put(m, "sfx100/machine_02.ogg", at + k * .28, .05 * g, lp=3, rate=2.0)


def shutter(m, at, g=1.0):
    put(m, "sfx100/switch_01.ogg", at, .1 * g, rate=1.4); put(m, "sfx100/noise_01.ogg", at + .01, .03 * g, lp=2, rate=2.4)


def ping(m, at, g=1.0):
    put(m, "sfx100/bell_02.ogg", at, .035 * g, lp=2, rate=2.2)


def design(m, tl):
    L = tl["lines"]
    end = L["10"]["end"]
    icon, dev, photo = W(tl, "02", "icon"), W(tl, "02", "developer"), W(tl, "03", "photo")
    skull, behind, go, left = W(tl, "04", "skull"), W(tl, "04", "behind"), W(tl, "05", "go"), W(tl, "05", "left")
    now, ninety = W(tl, "06", "now"), W(tl, "07", "ninety")
    mirror, corner, hurt, comp = W(tl, "08", "mirror"), W(tl, "08", "corner"), W(tl, "09", "hurt"), W(tl, "09", "company")
    buzzed = W(tl, "10", "buzzed")
    loop = buzzed + .25
    # cold open: the photo on his phone, a buzz, a sting, a drone and his heart
    buzz(m, L["01"]["start"] - .4); m.sting(0.05, .6); m.drone(0, end + 1.5, .5); m.heartbeat(0, L["02"]["start"], 1.2, .45)
    shutter(m, L["01"]["start"] - .05, .7)
    # the store page: taps, the install, the home screen with a gap where the icon should be
    put(m, "sfx100/switch_02.ogg", L["02"]["start"] + .25, .05, rate=1.8)
    for k in range(4): put(m, "sfx100/switch_02.ogg", L["02"]["start"] + .4 + k * .2, .015, lp=2, rate=2.4)
    put(m, "sfx100/bell_01.ogg", icon - .2, .03, lp=2, rate=1.6)
    put(m, "sfx100/weird_02.ogg", dev - .05, .035, lp=6, rate=.7)
    # texts: a ping per photo
    for k in range(3): ping(m, L["03"]["start"] + k * .9)
    buzz(m, photo - .1, .8)
    # the corridor: his steps, the shutter, the skull, behind him
    m.hum(m.mask(L["04"]["start"], L["06"]["start"]), .35)
    m.steps(L["04"]["start"] + .1, behind - .15, step=.55, amp=.18, accel=1.0, g=.8)
    shutter(m, skull - .05); m.boom(skull, .25); put(m, "creature/breath.ogg", skull + .1, .05, lp=10, rate=.5)
    shutter(m, behind - .05); m.sting(behind - .05, .55); put(m, "creature/grunt_02.ogg", behind + .1, .045, lp=8, rate=.55)
    # the empty mess hall, the cell he just left
    shutter(m, go - .05); put(m, "sfx100/dishes_02.ogg", go + .3, .02, lp=6, rate=.8)
    shutter(m, left - .05); put(m, "sfx100/door_open.ogg", left - .3, .05, lp=6, rate=.8)
    # right now: the live photo, he whips round, nothing
    shutter(m, now - .05, 1.2); m.sting(now, .7); m.heartbeat(now, L["07"]["start"] + .4, 1.5, .55)
    # ninety hours: a clock running fast
    t = L["07"]["start"]
    while t < L["08"]["start"] - .3:
        put(m, "sfx100/switch_01.ogg", t, .02, lp=3, rate=2.6); t += .12
    m.hum(m.mask(L["07"]["start"], end), .4)
    # hour ninety one: water at the sink, it's in the mirror, the corner of his eye
    put(m, "sfx100/splash_01.ogg", L["08"]["start"] + .05, .07, lp=4, rate=1.1); put(m, "sfx100/splash_02.ogg", L["08"]["start"] + .45, .05, lp=4, rate=1.2)
    m.sting(mirror - .05, .7); m.boom(mirror, .3); m.heartbeat(mirror, L["09"]["start"], 1.6, .6)
    m.flicker(corner - .1, .3, .35); put(m, "creature/breath.ogg", corner, .06, lp=10, rate=.5)
    # company: a slow breath next to him, a soft drone
    put(m, "creature/breath.ogg", hurt, .04, lp=12, rate=.45); put(m, "creature/breath.ogg", comp - .3, .05, lp=12, rate=.45)
    m.heartbeat(L["09"]["start"], L["10"]["start"], .9, .35)
    # my phone just buzzed (and loop to the cold open)
    buzz(m, L["10"]["start"] - .25, 1.1); buzz(m, buzzed + .1, 1.2)
    shutter(m, loop - .05, .8); m.sting(loop, .6)
    m.sting(end + .05, .7); m.boom(end + .1, .5)


ids = ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10"]
gaps = dict(zip(ids, [0.8, 0.45, 0.4, 0.45, 0.45, 0.4, 0.45, 0.45, 0.45, 0.45]))
build("scp1471", gaps, ["Based on SCP-1471 by LurkD", "scp-wiki.wikidot.com/scp-1471  ·  CC BY-SA 3.0"], design, tail=1.4, card_pad=0.5)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "scp1471/audio.wav", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-ar", str(SR), "scp1471/audio_n.wav"], check=True)
os.replace("scp1471/audio_n.wav", "scp1471/audio.wav")
