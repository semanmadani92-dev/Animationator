"""Narration + sound design for the 3D SCP-178 episode. Usage (from the kit3d dir): python scp178/build_audio.py ../kit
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


def slash(m, at, g=1.0, lp=0):
    """one claw rip: a fast swish, a wet tear, a body hit"""
    put(m, SW, at - .06, .16 * g, lp=lp, rate=.9)
    put(m, "sfx100/paper_04.ogg", at, .12 * g, lp=max(2, lp), rate=.7)
    put(m, "creature/eat_02.ogg", at + .02, .06 * g, lp=max(3, lp), rate=.8)
    m.boom(at, .45 * g)


def design(m, tl):
    L = tl["lines"]
    end = L["11"]["end"]
    on = L["04"]["start"] - .05
    sound, leaned, curious = W(tl, "05", "sound"), W(tl, "06", "leaned"), W(tl, "06", "curious")
    reached, touched = W(tl, "07", "reached"), W(tl, "07", "touched")
    claws, over = W(tl, "08", "claws"), W(tl, "08", "over")
    took, off = W(tl, "10", "took"), W(tl, "10", "off")
    stand = W(tl, "11", "standing")
    loop = L["11"]["start"] - .05
    # cold open
    m.sting(.05, .6); m.drone(0, L["02"]["start"], .5); m.heartbeat(0, L["02"]["start"], 1.0, .45)
    # the glasses slide over the table; an ordinary, humming room
    put(m, "sfx100/paper_02.ogg", L["02"]["start"] + .05, .07, lp=2, rate=.8)
    m.hum(m.mask(L["02"]["start"], on), .5)
    m.steps(L["03"]["start"], L["03"]["start"] + .1, amp=.1, g=.3)
    # glasses on
    put(m, "sfx100/paper_03.ogg", on - .1, .08, lp=2); m.sting(on + .08, .8); m.boom(on + .08, .5)
    m.drone(on, sound - .1, .9); m.heartbeat(on + .4, sound - .1, 1.0, .45)
    # "they don't make a sound": everything stops except his breath
    put(m, "creature/breath.ogg", sound + .15, .05, lp=2)
    # leaning in
    m.hum(m.mask(L["06"]["start"], L["07"]["start"]), .3); m.drone(leaned - .3, L["07"]["start"], .8)
    m.heartbeat(leaned, L["07"]["start"], .9, .5)
    # the test: he touches one
    m.hum(m.mask(L["07"]["start"], L["08"]["start"]), .45); m.drone(reached - .2, touched + .05, 1.0); m.sting(touched, .6)
    for k, h in enumerate([claws, claws + .55, over + .15]): slash(m, h, 1.0 + .1 * k)
    put(m, "creature/hurt_02.ogg", claws + .1, .09); put(m, "creature/hurt_04.ogg", over + .25, .09, rate=.95)
    put(m, "sfx100/slam_03.ogg", over + .95, .07, lp=4, rate=.7)
    # the recording: buzz, and the same cuts with nobody there
    t0 = L["09"]["start"]
    m.hum(m.mask(t0 - .05, L["10"]["start"] - .05), .9); m.flicker(t0 - .05, .5, .5)
    for h in (t0 + .3, t0 + .65, t0 + 1.0): slash(m, h, .4, lp=10)
    put(m, "sfx100/slam_03.ogg", t0 + 1.75, .04, lp=10, rate=.7)
    # glasses off: the drone cuts out
    m.drone(L["10"]["start"] - .05, off, 1.0); put(m, "sfx100/paper_02.ogg", took, .07, lp=2)
    m.hum(m.mask(off, loop), .35)
    # the empty room, then the glasses cover our view
    m.heartbeat(loop, stand - .6, 1.0, .5)
    put(m, "sfx100/paper_03.ogg", stand - .7, .08, lp=2); m.sting(stand - .4, .9); m.boom(stand - .4, .6); m.drone(stand - .4, end + 1, .9)


ids = ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11"]
gaps = dict(zip(ids, [0.5, 0.5, 0.4, 0.35, 0.5, 0.5, 0.45, 0.35, 0.6, 0.8, 0.5]))
build("scp178", gaps, ["Based on SCP-178 by 91stCataclysm", "scp-wiki.wikidot.com/scp-178  ·  CC BY-SA 3.0"], design, tail=1.4, card_pad=0.7)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "scp178/audio.wav", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-ar", str(SR), "scp178/audio_n.wav"], check=True)
os.replace("scp178/audio_n.wav", "scp178/audio.wav")
