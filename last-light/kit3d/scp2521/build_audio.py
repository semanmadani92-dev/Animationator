"""Narration + sound design for the 3D SCP-2521 episode. Usage (from the kit3d dir): python scp2521/build_audio.py ../kit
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


def keys(m, a, b, g=1.0):
    """keyboard typing: quick soft wooden ticks"""
    t, k = a, 0
    while t < b:
        put(m, f"sfx100/wooden_0{1 + k % 3}.ogg", t, .02 * g, lp=2, rate=2.4 + (k * .37 % .6)); t += .09 + (k * .61 % 1) * .08; k += 1


def creak(m, at, g=1.0):
    """long limbs unfolding: low, slowed creaks"""
    for k in range(3): put(m, "sfx100/weird_02.ogg", at + k * .22, .03 * g, lp=6, rate=.55 - .05 * k)


def design(m, tl):
    L = tl["lines"]
    end = L["09"]["end"]
    pic = W(tl, "02", "pictures")
    typed = W(tl, "03", "typed")
    blank, empty = W(tl, "04", "blank"), W(tl, "04", "empty")
    who = W(tl, "05", "whoever")
    loud, point = W(tl, "06", "loud"), W(tl, "06", "point")
    black, arms, every = W(tl, "07", "black"), W(tl, "07", "arms"), W(tl, "07", "every")
    tell, time_ = W(tl, "08", "telling"), W(tl, "08", "time")
    loop = L["09"]["start"] - .05
    # cold open: something huge breathing behind him
    m.sting(0.05, .6); m.drone(0, end + 1.5, .45); m.heartbeat(0, L["02"]["start"], 1.2, .4); creak(m, .4, 1.0)
    # the records office: fluorescent hum, paper
    m.hum(m.mask(L["02"]["start"], loop), .28)
    put(m, "sfx100/paper_01.ogg", pic - .1, .04, lp=2)
    # the doctor types one sentence
    keys(m, typed, L["03"]["end"] + .2)
    # the page goes blank, the lights die, the chair spins
    m.boom(blank - .15, .4); m.flicker(blank - .15, .7, .6); creak(m, blank - .1, .9)
    put(m, "sfx100/spring_03.ogg", blank + .5, .03, lp=3, rate=.8); m.sting(empty, .5)
    m.heartbeat(blank, L["05"]["end"], 1.2, .35)
    put(m, "sfx100/bell_02.ogg", who, .02, lp=2, rate=.7)
    # we only point
    put(m, "sfx100/switch_01.ogg", loud, .03, lp=2); put(m, "sfx100/paper_03.ogg", point, .04, lp=2)
    # the corridor: flicker, limbs unfolding, steps
    m.flicker(L["07"]["start"], 1.2, .5); m.boom(black - .05, .3); creak(m, arms - .2, 1.3)
    m.steps(L["07"]["start"] + .3, L["08"]["start"], step=.6, amp=.18, accel=.95, g=.7)
    m.sting(every, .45)
    # the realisation
    m.heartbeat(tell - .3, loop, 1.3, .55); m.boom(time_, .35)
    # loop to the cold open
    m.sting(loop, .6); creak(m, loop + .2, 1.2)
    m.sting(end + .05, .7); m.boom(end + .1, .5)


ids = ["01", "02", "03", "04", "05", "06", "07", "08", "09"]
gaps = dict(zip(ids, [0.8, 0.45, 0.4, 0.4, 0.45, 0.4, 0.45, 0.45, 0.5]))
build("scp2521", gaps, ["Based on SCP-2521 by LurkD", "scp-wiki.wikidot.com/scp-2521  ·  CC BY-SA 3.0"], design, tail=1.4, card_pad=0.5)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "scp2521/audio.wav", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-ar", str(SR), "scp2521/audio_n.wav"], check=True)
os.replace("scp2521/audio_n.wav", "scp2521/audio.wav")
