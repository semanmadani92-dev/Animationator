"""Narration + sound design for the 3D SCP-457 episode. Usage (from the kit dir): python scp457/build_audio.py <ll kit dir>"""
import sys
sys.path.insert(0, sys.argv[1])
import numpy as np
from ll_audio import W, build

SR = 24000
rng = np.random.default_rng(457)


def crackle(m, a, b, rate=18, g=1.0):
    """fire: random pops and snaps over a soft roar"""
    n = int((b - a) * SR)
    if n <= 0: return
    y = np.zeros(n)
    for k in rng.uniform(0, n - 400, int((b - a) * rate)).astype(int):
        L = int(rng.uniform(60, 300)); th = np.arange(L) / SR
        y[k:k + L] += rng.normal(0, 1, L) * np.exp(-th * rng.uniform(150, 600)) * rng.uniform(.2, 1)
    m.add(y * .25 * g, a)


def roar(m, a, b, g=1.0):
    """the low breathy rumble of a big fire"""
    n = int((b - a) * SR); th = np.arange(n) / SR
    y = m.noise(n, 40) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.7 * th)) * np.minimum(1, th / .4) * np.minimum(1, (b - a - th) / .4)
    m.add(y * .5 * g, a)


def hiss(m, a, b, g=1.0):
    """water on fire / a hose: bright noise"""
    n = int((b - a) * SR); th = np.arange(n) / SR
    y = rng.normal(0, 1, n) - m.noise(n, 3) * 2
    m.add(y * np.minimum(1, th / .08) * np.minimum(1, (b - a - th) / .3) * .07 * g, a)


def whoomp(m, at, g=1.0):
    """fire catching: a fast swell of low noise"""
    n = int(.9 * SR); th = np.arange(n) / SR
    m.add(m.noise(n, 25) * np.minimum(1, th / .12) * np.exp(-th * 3) * 1.2 * g, at)


def strike(m, at, g=1.0):
    """a match striking, then the flare"""
    n = int(.5 * SR); th = np.arange(n) / SR
    m.add(rng.normal(0, 1, n) * np.exp(-th * 30) * .4 * g, at); whoomp(m, at + .05, .35 * g)


def drip(m, at, g=1.0):
    n = int(.25 * SR); th = np.arange(n) / SR
    f = 900 + 1400 * np.exp(-th * 30)
    m.add(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-th * 25) * .12 * g, at)


def design(m, tl):
    L = tl["lines"]
    end = L["08"]["end"]
    stopped, stood = W(tl, "03", "stopped"), W(tl, "04", "stood")
    burned, open_ = W(tl, "05", "burned"), W(tl, "05", "open")
    split, went = W(tl, "06", "split"), W(tl, "06", "went")
    hose, drain = W(tl, "07", "hose"), W(tl, "08", "drain")
    # cold open: a dark wet cell, one little flame by the drain
    m.sting(0.05, 1.1); m.boom(0.05, .9); strike(m, .15, .8)
    crackle(m, .3, L["03"]["start"], 5, .5)
    for k in range(10): drip(m, .5 + k * .9 + rng.uniform(0, .3), .7)
    m.hum(m.mask(0, stopped), .7); m.heartbeat(L["02"]["start"], stopped, 1.0, .7)
    m.clunk(L["02"]["start"] + 1.1, .7)                                            # the feeding hatch
    # the sprinklers die: a falling whine, then silence... then it catches
    n = int(1.2 * SR); th = np.arange(n) / SR
    m.add(np.sin(2 * np.pi * np.cumsum(300 * np.exp(-th * 2)) / SR) * np.exp(-th * 2.5) * .12, stopped)
    m.flicker(stopped + .2, .6, .5)
    whoomp(m, L["04"]["start"], .8); crackle(m, L["04"]["start"], end + 2, 22, 1.0)
    roar(m, L["04"]["start"] + .3, L["07"]["start"] + .2, .8); m.drone(L["04"]["start"], end + 1.5, 1.0)
    whoomp(m, stood - .1, 1.3); m.boom(stood, .9)
    # it burns a word into the wall: sizzling strokes
    for k in range(4): hiss(m, burned + .2 + k * .32, burned + .45 + k * .32, .5)
    m.sting(open_, 1.0); m.boom(open_ + .05, .8)
    # it splits; the two fight: blasts of flame
    whoomp(m, split, 1.6); m.boom(split + .05, 1.2); roar(m, split, L["07"]["end"], .6)
    for k in range(6): whoomp(m, went + k * .42, .9); m.crack(went + k * .42 + .05, .4)
    m.heartbeat(split, L["07"]["end"], 1.6, 1.0)
    # the hose: a long hiss, steam, the fire dying
    hiss(m, hose - .05, L["08"]["start"] + .4, 1.4); m.wind(hose, L["08"]["start"] + 1.0, .8)
    # quiet: drips... and one little crackle in the drain
    for k in range(6): drip(m, L["08"]["start"] + .2 + k * .55, .8)
    strike(m, drain - .15, .7); crackle(m, drain, end + 1.5, 10, .6)
    m.sting(end - .3, 1.1); m.boom(end + .1, 1.1)                                    # back to the start


ids = [f"{i:02d}" for i in range(1, 9)]
gaps = dict(zip(ids, [0.9, 0.3, 0.35, 0.3, 0.35, 0.3, 0.35, 0.4]))
build("scp457", gaps, ["Based on SCP-457 from the SCP Wiki", "scp-wiki.wikidot.com/scp-457  ·  CC BY-SA 3.0"], design, tail=1.4, card_pad=0.45)
