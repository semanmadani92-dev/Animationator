"""Narration + sound design for the 3D SCP-999 episode. Usage (from the kit dir): python scp999/build_audio.py <ll kit dir>"""
import sys
sys.path.insert(0, sys.argv[1])
import numpy as np
from ll_audio import W, build

SR = 24000


def tone(m, f, at, dur, g, decay=6.0, shape="sin"):
    th = np.arange(int(dur * SR)) / SR
    y = np.sin(2 * np.pi * f * th) if shape == "sin" else np.sign(np.sin(2 * np.pi * f * th)) * .5
    m.add(y * np.exp(-th * decay) * np.minimum(1, th / .005) * g, at)


def gurgle(m, at, dur, g=1.0, pitch=1.0):
    """999's happy wet cooing: a bubbly, rising-falling warble"""
    th = np.arange(int(dur * SR)) / SR
    f = pitch * (380 + 160 * np.sin(2 * np.pi * 1.7 * th) + 60 * np.sin(2 * np.pi * 9 * th))
    ph = 2 * np.cumsum(f) / SR * np.pi
    bub = (np.sin(2 * np.pi * 14 * th) > .2).astype(float) * .5 + .5
    env = np.sin(np.pi * np.clip(th / dur, 0, 1)) ** .7
    m.add((np.sin(ph) + .3 * np.sin(2 * ph)) * bub * env * .05 * g, at)


def squish(m, at, g=1.0):
    n = int(.35 * SR); th = np.arange(n) / SR
    y = m.noise(n, 6) * np.exp(-th * 9) + np.sin(2 * np.pi * (180 - 300 * th) * th) * np.exp(-th * 12)
    m.add(y * .25 * g, at)


def music_box(m, a, b, g=1.0):
    """a little major-key lullaby while it plays with him"""
    notes = [72, 76, 79, 84, 79, 76, 77, 81, 84, 81, 77, 74, 76, 79, 83, 79]
    k, i = a, 0
    while k < b:
        f = 440 * 2 ** ((notes[i % len(notes)] - 69) / 12)
        tone(m, f, k, .9, .06 * g, 4); tone(m, f * 2, k, .5, .015 * g, 7)
        k += .3; i += 1


def gunshot(m, at, g=1.0):
    n = int(.6 * SR); th = np.arange(n) / SR
    m.add((m.noise(n, 1) * np.exp(-th * 25) * .9 + np.sin(2 * np.pi * 70 * th) * np.exp(-th * 10) * .5) * g, at)


def design(m, tl):
    L = tl["lines"]
    opened, orange, move, tick = W(tl, "03", "opened"), W(tl, "03", "orange"), W(tl, "04", "move"), W(tl, "05", "tickling")
    leap = L["04"]["start"] + .15; land = leap + .55
    bullet, tmrw, end = W(tl, "07", "bullet"), W(tl, "08", "tomorrow"), L["08"]["end"]
    m.sting(0.05, 1.3); m.boom(0.05, 1.0)                                  # cold open
    m.hum(m.mask(0, tick), .9); m.drone(0, tick, .8)
    gurgle(m, .6, 1.4, .5, .7)                                             # something wet in the dark
    m.heartbeat(L["02"]["start"], tick, 1.0, .8)
    m.clunk(opened, 1.0); m.scrape(opened + .05, 1.0, .8)                  # the pen door grinds up
    for k in range(5): squish(m, opened + .7 + k * .45, .6)                # it slides out
    m.sting(orange, .8)
    squish(m, leap, 1.2); m.boom(land, .8); squish(m, land, 1.5)           # it lands on him
    m.cry(land + .1, 1.2, .5)
    # the twist: warm, silly, happy
    gurgle(m, tick - .2, 2.5, 1.4, 1.0); gurgle(m, tick + 2.2, 2.0, 1.1, 1.2)
    music_box(m, tick, L["07"]["start"] - .1, 1.0)
    for k in range(10): squish(m, tick + k * .27, .35)
    gurgle(m, L["06"]["start"] + 1.0, 1.6, 1.0, 1.1); gurgle(m, L["06"]["start"] + 3.4, 1.4, .9, 1.3)
    # archive footage: tape hiss, the shot, a sad little whimper, then it is fine
    m.wind(L["07"]["start"], L["08"]["start"], .35)
    gunshot(m, bullet, 1.0); squish(m, bullet + .02, 1.3)
    gurgle(m, bullet + .4, 1.0, .9, .6)
    music_box(m, L["08"]["start"], tmrw - .1, .8)
    gurgle(m, L["08"]["start"] + .3, 1.2, 1.0, 1.2)
    # "Tomorrow...": the music cuts, the lights flicker, stone scrapes in the dark
    m.boom(tmrw - .1, 1.0); m.hum(m.mask(tmrw, end + .5), .9); m.drone(tmrw, end + .5, 1.2)
    for k in range(4): m.flicker(tmrw + .2 + k * .55, .3, .6)
    m.scrape(end - 1.0, .7, 1.2); m.heartbeat(tmrw, end, 1.4, 1.0)
    m.sting(end - .6, 1.2); m.boom(end + .1, 1.2)                          # back to the start


ids = [f"{i:02d}" for i in range(1, 9)]
gaps = dict(zip(ids, [1.1, 0.45, 0.4, 0.45, 0.5, 0.45, 0.6, 0.5]))
build("scp999", gaps, ["Based on SCP-999 by ProfSnider", "scp-wiki.wikidot.com/scp-999  ·  CC BY-SA 3.0"], design, tail=2.6, card_pad=1.3)
