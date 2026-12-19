"""Narration + sound design for the 3D SCP-076 episode. Usage (from the kit dir): python scp076/build_audio.py <ll kit dir>
Recorded CC0 sounds (OpenGameArt packs in /home/user/sfx_cc0), loudness-normalised (about -16 LUFS, peaks under -1.5 dBTP).
Able's own lines (08m, 09m) are in script.json, so they get captions and timings like the narration."""
import os, subprocess, sys
sys.path.insert(0, sys.argv[1])
import librosa
import numpy as np
from ll_audio import W, build

SR = 24000
SFX = "/home/user/sfx_cc0"
rng = np.random.default_rng(76)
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


def chains(m, at, g=1.0):
    """chains rattling against stone"""
    for k in range(4): put(m, f"sfx100/metal_0{1 + k % 7}.ogg", at + k * .07 + .02 * rng.random(), .05 * g, lp=3, rate=1.6 + .3 * rng.random())


def scrub(m, a, b, g=1.0):
    t, k = a, 0
    while t < b:
        put(m, f"swish/swishes/swish-{1 + k % 6}.wav", t, .04 * g, lp=14, rate=2.0)
        put(m, "sfx100/splash_01.ogg", t + .05, .015 * g, lp=10, rate=1.5); t += .55; k += 1


def shots(m, a, b, g=1.0):
    t = a
    while t < b:
        put(m, "sfx100/explosion.ogg", t, .09 * g, lp=2, rate=2.4); t += .16 + .08 * rng.random()


def design(m, tl):
    L = tl["lines"]
    end = L["09m"]["end"]
    thousand, keys, coffin, able = W(tl, "02", "thousand"), W(tl, "03", "keys"), W(tl, "03", "coffin"), W(tl, "04", "able")
    kills, blades, dies, box = W(tl, "05", "kills"), W(tl, "05", "blades"), W(tl, "06", "dies"), W(tl, "06", "box")
    blood, broken, door = W(tl, "07", "blood"), W(tl, "08", "broken"), W(tl, "08", "door")
    # cold open: the blades up in front of him, a drone, his heart
    m.sting(0.05, .6); m.drone(0, end + 1.5, .55); m.heartbeat(0, L["02"]["start"], 1.2, .5)
    put(m, "sfx100/metal_07.ogg", .1, .06, lp=2, rate=1.5)
    # the cube: deep hum, cold air, the locks
    m.hum(m.mask(L["02"]["start"], L["08"]["start"] - .3), .45)
    put(m, "creature/breath.ogg", thousand - .2, .05, lp=12, rate=.5)
    for k in range(5): put(m, "sfx100/metal_05.ogg", keys - .15 + k * .09, .035, lp=3, rate=2.2)
    chains(m, coffin, .8)
    # the coffin jolts at his name
    chains(m, able - .05, 1.3); m.boom(able, .35); put(m, "creature/grunt_02.ogg", able + .15, .05, lp=8, rate=.6)
    # the killing corridor: running feet, the blade growing, the cut, gunfire, he drops
    m.steps(L["05"]["start"] + .1, blades - .1, step=.28, amp=.2, accel=1.0, g=.9)
    put(m, "sfx100/metal_07.ogg", blades, .09, lp=2, rate=1.3)
    put(m, "swish/swishes/swish-4.wav", blades + .7, .12, rate=.8); put(m, "hits/hits/hit17.mp3.flac", blades + .85, .12)
    put(m, "creature/hurt_03.ogg", blades + 1.0, .06, lp=4)
    shots(m, L["06"]["start"], dies + .1, 1.0)
    put(m, "sfx100/slam_04.ogg", dies + .35, .1, lp=6, rate=.8)
    # back in the box: chains, a heartbeat that isn't his
    chains(m, box, 1.0); m.heartbeat(box, L["07"]["start"], .95, .35)
    # scrubbing the blood
    scrub(m, L["07"]["start"], L["08"]["start"] - .4)
    # tonight: lights die, the chains on the floor, the door, the alarm, his heart
    m.clunk(L["08"]["start"] - .35, .8); m.flicker(L["08"]["start"] - .55, .4, .4)
    chains(m, broken - .1, .9); put(m, "sfx100/door_open.ogg", door, .08, lp=6, rate=.8)
    m.heartbeat(L["08"]["start"], end, 1.0, .6)
    m.steps(L["08m"]["start"] - .9, L["08m"]["start"] + .1, step=.5, amp=.2, accel=1.0, g=.9)
    put(m, "sfx100/metal_07.ogg", L["09m"]["start"] - .9, .08, lp=2, rate=1.5)
    m.sting(L["09m"]["start"] - .05, .5)
    m.sting(end + .05, .7); m.boom(end + .1, .6)


ids = ["01", "02", "03", "04", "05", "06", "07", "08", "08m", "09", "09m"]
gaps = dict(zip(ids, [0.8, 0.45, 0.4, 0.45, 0.45, 0.45, 0.55, 0.45, 0.4, 0.45, 0.35]))
build("scp076", gaps, ["Based on SCP-076 by Kain Pathos Crow, rewritten by DrClef", "scp-wiki.wikidot.com/scp-076  ·  CC BY-SA 3.0"], design, tail=1.4, card_pad=0.5)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "scp076/audio.wav", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-ar", str(SR), "scp076/audio_n.wav"], check=True)
os.replace("scp076/audio_n.wav", "scp076/audio.wav")
