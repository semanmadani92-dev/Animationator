"""Narration + sound design for the 3D SCP-3008 episode. Usage (from the kit3d dir): python scp3008/build_audio.py ../kit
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


def thunk(m, at, g=1.0):
    """a bank of store lights switching off: a loud electrical thunk"""
    m.clunk(at, .55 * g); m.boom(at, .5 * g); put(m, "sfx100/switch_02.ogg", at, .16 * g, lp=2, rate=.8); put(m, "sfx100/slam_05.ogg", at + .01, .1 * g, lp=3, rate=.7)


def chime(m, at, g=.05):
    """the shop's ding-dong, a little out of tune"""
    tc = np.arange(int(1.1 * SR)) / SR
    for i, f in enumerate((587, 466)):
        m.add((np.sin(2 * np.pi * f * tc) + .4 * np.sin(2 * np.pi * f * 2.01 * tc)) * np.exp(-tc * 3.2) * np.minimum(1, tc / .005), at + i * .34, g)


def store(m, a, b, g=1.0):
    """daytime: light hum, air, and cheap shop music far away"""
    m.hum(m.mask(a, b), .55 * g); m.wind(a, b, .16 * g)
    k = a + .1; i = 0
    while k < b - .3:
        f = (523, 659, 784, 659, 587, 698, 880, 698)[i % 8] / 2; tc = np.arange(int(.5 * SR)) / SR
        m.add(np.sin(2 * np.pi * f * tc) * np.exp(-tc * 6) * np.minimum(1, tc / .01), k, .02 * g); k += .3; i += 1


def design(m, tl):
    L = tl["lines"]
    S = lambda i: L[i]["start"] - .05  # noqa: E731
    end = L["12"]["end"]
    # cold open: dark aisle, slow heavy steps, it bends down
    m.sting(.05, .6); m.boom(.08, .6); m.drone(0, S("02"), 1.1); m.steps(.2, S("02"), step=.62, amp=.3, accel=1.0, g=.6); put(m, "creature/breath.ogg", 1.0, .08, lp=4, rate=.6); m.sting(S("02") - .35, .4)
    # day: the store that never ends
    store(m, S("02"), S("04")); m.steps(S("02") + .1, W(tl, "02", "but"), step=.5, amp=.1, accel=1.0, g=.5); c = W(tl, "02", "but") - .75; put(m, SW, c, .1, lp=3, rate=.45); m.boom(c + 1.3, .5)
    # the doors are gone
    d = W(tl, "03", "doors") - .15; m.steps(S("03"), W(tl, "03", "turned") - .3, step=.5, amp=.1, accel=1.0, g=.5); put(m, SW, W(tl, "03", "turned") - .2, .1, lp=2, rate=.7); m.sting(d, .5); m.boom(d, .5)
    # no faces
    store(m, S("04"), S("06"), .8); f = W(tl, "04", "faces"); m.sting(f - .1, .4); m.drone(S("04"), W(tl, "04", "some"), .8)
    m.steps(W(tl, "04", "some"), S("06"), step=.6, amp=.13, accel=1.0, g=.55)
    # lights out, bank by bank
    t0 = W(tl, "06", "lights") - .25; m.hum(m.mask(S("06"), t0 + 1.0), .6)
    for i in range(6): thunk(m, t0 + i * .2, .45 + .11 * i)
    m.drone(t0 + 1.0, S("08"), 1.3)
    # they all speak
    chime(m, S("07") - .62); put(m, "sfx100/wooden_02.ogg", S("07") + .2, .06, lp=3, rate=.6)
    # chase
    a, b = S("08"), S("09"); m.sting(a, .65); m.boom(a, .8); m.steps(a, b, step=.24, amp=.34, accel=1.0, g=.7); m.steps(a + .1, b, step=.19, amp=.3, accel=1.0, g=.5); m.heartbeat(a, b, .5, .6); m.drone(a, b, 1.3)
    for i in range(4): put(m, SW, a + .3 + i * .42, .08, lp=2, rate=.8)
    put(m, "sfx100/slam_03.ogg", b - .02, .16, lp=2, rate=.7)
    # town: fire crackle, then chalk marks
    n = int((S("10") - b) * SR); cr = m.noise(n, 3) * (m.rng.random(n) > .9985).astype(float); cr = np.convolve(cr, np.exp(-np.arange(400) / 60), "same"); m.add(np.tanh(cr * 6), b, .1); m.wind(b, S("10"), .3)
    w = W(tl, "09", "some")
    for i in range(4): m.scrape(w + .15 + i * .35, .16, .22)
    # the exit moves
    q, v = W(tl, "10", "but") - .05, W(tl, "10", "moves") - .1; store(m, S("10"), S("12"), .8); m.crack(q, .12); m.boom(q, .6); put(m, SW, v - .1, .12, lp=3, rate=.5); m.sting(v, .35)
    # he runs for it
    r = W(tl, "11", "that") - .15; m.heartbeat(S("11"), S("12"), .6, .5); m.steps(r, S("12"), step=.24, amp=.3, accel=1.0, g=.6)
    # thunk, thunk, thunk
    for i, o in enumerate((-.02, .28, .58)): thunk(m, L["12"]["start"] + o, .8 + .15 * i)
    g = L["12"]["start"] + 1.15; m.flicker(L["12"]["start"] + .6, .5, .6); m.drone(g - .3, end + .45, 1.5); m.heartbeat(g, end + .4, .5, .8); m.steps(g + .1, end + .2, step=.5, amp=.34, accel=1.0, g=.6)
    put(m, "creature/breath.ogg", g + .4, .1, lp=3, rate=.55); m.sting(end + .05, .6); m.boom(end + .42, .9); thunk(m, end + .42, .8)


ids = ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11", "12"]
gaps = dict(zip(ids, [0.4, 0.45, 0.35, 0.35, 0.35, 0.35, 0.85, 0.3, 0.4, 0.35, 0.35, 0.3]))
build("scp3008", gaps, ["Based on SCP-3008 by Mortos", "scp-wiki.wikidot.com/scp-3008  ·  CC BY-SA 3.0"], design, tail=1.4, card_pad=0.8)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "scp3008/audio.wav", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-ar", str(SR), "scp3008/audio_n.wav"], check=True)
os.replace("scp3008/audio_n.wav", "scp3008/audio.wav")
