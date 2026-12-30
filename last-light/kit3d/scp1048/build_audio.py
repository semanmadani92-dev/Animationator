"""Narration + sound design for the 3D SCP-1048 episode. Usage (from the kit3d dir): python scp1048/build_audio.py ../kit
Recorded CC0 sounds (OpenGameArt "100 CC0 SFX" and "80 CC0 creature SFX" in /home/user/sfx_cc0), loudness-normalised (about -16 LUFS, peaks under -1.5 dBTP)."""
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


def patter(m, a, b, g=1.0, step=.16):
    """tiny soft bear footsteps"""
    t, k = a, 0
    while t < b:
        put(m, f"sfx100/wooden_0{1 + k % 3}.ogg", t, .012 * g, lp=6, rate=2.8 + (k * .37 % .5)); t += step; k += 1


def music_box(m, a, b, g=1.0):
    """a slow, detuned music-box figure (sine plinks)"""
    notes = [0, 4, 7, 12, 7, 4, 2, 5]
    t, k = a, 0
    while t < b:
        f = 880 * 2 ** ((notes[k % len(notes)] - .3 * (k % 3 == 2)) / 12)
        n = int(1.2 * SR); tt = np.arange(n) / SR
        y = (np.sin(2 * np.pi * f * tt) + .3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 3.5)
        m.add(y * .035 * g, t); t += .42; k += 1


def shriek(m, at, dur=2.2, g=1.0):
    """1048-A's high shriek: a slowed creature scream pitched up, with a whine on top"""
    put(m, "creature/scream_02.ogg", at, .2 * g, rate=.7)
    put(m, "creature/scream_01.ogg", at + .12, .14 * g, rate=.62)
    n = int(dur * SR); tt = np.arange(n) / SR
    y = np.sin(2 * np.pi * (2600 + 300 * np.sin(tt * 9)) * tt) * np.minimum(1, tt * 8) * np.exp(-tt * .9)
    m.add(y * .05 * g, at)


def design(m, tl):
    L = tl["lines"]
    end = L["09"]["end"]
    loves, hugged, drew = W(tl, "02", "loves"), W(tl, "03", "hugged"), W(tl, "03", "drew")
    woke, missing = W(tl, "04", "woke"), W(tl, "04", "missing")
    friend = W(tl, "05", "friend")
    made, ears = W(tl, "06", "made"), W(tl, "06", "ears")
    scream, grew, every = W(tl, "07", "screamed"), W(tl, "07", "grew"), W(tl, "07", "everyone")
    banned = W(tl, "08", "banned")
    bed = W(tl, "09", "bed")
    loop = L["09"]["start"] - .05
    # cold open: a bed spring, a sting, his heartbeat
    m.sting(0.05, .6); m.drone(0, end + 1.5, .4); m.heartbeat(0, L["02"]["start"], 1.2, .4)
    put(m, "sfx100/spring_03.ogg", .5, .03, lp=3, rate=.8)
    # the cute part: music box, tiny steps, a happy squeak
    music_box(m, L["02"]["start"], L["04"]["start"], 1.0)
    m.hum(m.mask(L["02"]["start"], L["04"]["start"]), .22)
    patter(m, L["02"]["start"] + .1, L["03"]["start"], 1.0)
    put(m, "creature/cute_03.ogg", loves, .05, rate=1.1)
    put(m, "creature/cute_05.ogg", hugged + .1, .05, rate=1.1)
    put(m, "sfx100/paper_02.ogg", drew, .05, lp=2)
    # night: the music box slows and drops, snoring, then the morning sting
    music_box(m, L["04"]["start"], missing - .4, .6)
    put(m, "creature/snore.ogg", L["04"]["start"] + .1, .05, lp=2)
    m.sting(missing - .3, .6); m.boom(missing - .3, .3); m.heartbeat(missing, L["05"]["end"], 1.3, .35)
    # cctv: buzz, two sets of tiny steps
    m.hum(m.mask(L["05"]["start"], L["06"]["start"]), .4)
    patter(m, L["05"]["start"], L["06"]["start"], .9, .18); patter(m, L["05"]["start"] + .07, L["06"]["start"], .7, .2)
    put(m, "sfx100/weird_03.ogg", friend, .03, lp=4, rate=.7)
    # 1048-A close-up: wet creak
    put(m, "creature/misc_04.ogg", made - .1, .05, lp=3, rate=.7); m.sting(ears, .45)
    # the shriek, ears growing, bodies falling
    shriek(m, scream - .1, 2.4, 1.0); m.flicker(scream, 1.4, .5)
    for k in range(6): put(m, "creature/eat_0%d.ogg" % (1 + k % 4), grew + k * .3, .035, lp=3, rate=.8)
    put(m, "creature/cough_02.ogg", every + .1, .05, rate=.9)
    put(m, "sfx100/slam_03.ogg", every + .9, .07, lp=4, rate=.7); put(m, "sfx100/slam_05.ogg", every + 1.25, .06, lp=4, rate=.7)
    # how many: dark hall, many tiny steps, a slow broken music box
    m.flicker(L["07b"]["start"], .6, .4)
    for k in range(4): patter(m, L["07b"]["start"] + .05 * k, L["08"]["start"], .5, .19 + .02 * k)
    music_box(m, L["07b"]["start"] + .2, L["08"]["start"], .45)
    m.sting(W(tl, "07b", "built"), .4)
    # the notice
    m.hum(m.mask(L["08"]["start"], loop), .25)
    m.steps(L["08"]["start"], L["08"]["start"] + 1.1, step=.5, amp=.15, accel=1.0, g=.6)
    put(m, "sfx100/paper_03.ogg", banned, .04, lp=2)
    # loop to the cold open
    m.sting(loop, .6); m.heartbeat(loop, end + .5, 1.4, .5)
    music_box(m, bed - .2, end + .8, .5)
    m.sting(end + .05, .7); m.boom(end + .1, .5)


ids = ["01", "02", "03", "04", "05", "06", "07", "07b", "08", "09"]
gaps = dict(zip(ids, [0.8, 0.5, 0.45, 0.5, 0.5, 0.45, 0.5, 0.55, 0.5, 0.55]))
build("scp1048", gaps, ["Based on SCP-1048 by trennerdios", "scp-wiki.wikidot.com/scp-1048  ·  CC BY-SA 3.0"], design, tail=1.4, card_pad=0.5)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "scp1048/audio.wav", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-ar", str(SR), "scp1048/audio_n.wav"], check=True)
os.replace("scp1048/audio_n.wav", "scp1048/audio.wav")
