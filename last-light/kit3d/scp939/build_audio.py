"""Narration + sound design for the 3D SCP-939 episode. Usage (from the kit dir): python scp939/build_audio.py <ll kit dir>
Recorded CC0 sounds (OpenGameArt packs in /home/user/sfx_cc0), quiet and loudness-normalised (about -16 LUFS, peaks under -1.5 dBTP).
The creature's own lines (05m, 08m) are in script.json, so they get captions and timings like the narration."""
import os, subprocess, sys
sys.path.insert(0, sys.argv[1])
import librosa
import numpy as np
from ll_audio import W, build

SR = 24000
SFX = "/home/user/sfx_cc0"
rng = np.random.default_rng(939)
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


def claw(m, at, g=1.0):
    """a claw tick on concrete: a short wooden knock, pitched up and thinned"""
    put(m, f"sfx100/wooden_0{rng.integers(1, 4)}.ogg", at, .07 * g, lp=2, rate=1.6)


def breath(m, at, g=1.0, rate=.75):
    put(m, "creature/breath.ogg", at, .2 * g, lp=4, rate=rate)


def growl(m, at, g=1.0, rate=.6):
    put(m, f"creature/monster_0{rng.integers(1, 4)}.ogg", at, .16 * g, lp=8, rate=rate)


def sniff(m, at, n=3, g=1.0):
    for k in range(n):
        x = rng.normal(0, 1, int(.09 * SR)) * np.hanning(int(.09 * SR))
        m.add(np.convolve(x, np.ones(6) / 6, "same") * .05 * g, at + k * .13)


def design(m, tl):
    L = tl["lines"]
    end = L["08m"]["end"]
    eyes, teeth, sound = W(tl, "02", "eyes"), W(tl, "02", "teeth"), W(tl, "03", "sound")
    out, heard = W(tl, "05", "out"), W(tl, "05", "heard")
    past, stopped, name, voice = W(tl, "07", "past"), W(tl, "08", "stopped"), W(tl, "08", "name"), W(tl, "08", "voice")
    # cold open: it breathes right beside him
    m.sting(0.05, .6); m.drone(0, end + 1.5, .6); breath(m, .3, 1.0); breath(m, 1.7, .8, .7)
    m.heartbeat(0, L["02"]["start"], 1.2, .5)
    # containment: hum, a slow growl, the jaw opening
    m.hum(m.mask(L["02"]["start"], L["05"]["start"]), .45)
    growl(m, eyes - .2, .8); put(m, "creature/burble_01.ogg", teeth, .12, lp=5, rate=.8)
    # it is blind; the clipboard drops; it hits the glass
    sniff(m, L["03"]["start"] + .2, 4, .9); put(m, "sfx100/wooden_01.ogg", sound + .32, .3, lp=2)
    growl(m, sound + .2, 1.1, .8); put(m, "sfx100/slam_02.ogg", sound + .45, .3, lp=3); m.crack(sound + .47, .6)
    # mimicry: garbled voices, very low
    for k in range(5): growl(m, L["04"]["start"] + .4 + k * .7, .35, .9 + .1 * k)
    # the power dies: a clunk, the hum winds down, the bars slide open
    m.clunk(out, .8); m.flicker(out - .3, .4, .4); m.scrape(out + .25, .7, .5)
    n = int(1.2 * SR); th = np.arange(n) / SR
    m.add(np.sin(2 * np.pi * np.cumsum(120 - 90 * th / 1.2) / SR) * (1 - th / 1.2) * .04, out)
    m.heartbeat(heard, end, .9, .6)
    for k in range(4): claw(m, L["05m"]["start"] + .2 + k * .55, .5)        # far down the corridor
    # it walks past him: claws left to right, sniffing, breathing
    t, k = L["07"]["start"] + .1, 0
    while t < stopped:
        claw(m, t, .8 + .6 * (abs(t - past) < 1.2)); t += .32; k += 1
    sniff(m, past - .4, 3, 1.2); breath(m, past - .1, .8)
    # it stops... comes back... right beside him
    breath(m, name - .1, 1.2, .7); put(m, "creature/burble_02.ogg", voice, .14, lp=5, rate=.7)
    m.sting(end + .05, .7); m.boom(end + .1, .6)


ids = ["01", "02", "03", "04", "05", "05m", "06", "07", "08", "08m"]
gaps = dict(zip(ids, [0.8, 0.45, 0.4, 0.4, 0.45, 0.45, 0.45, 0.4, 0.45, 0.35]))
build("scp939", gaps, ["Based on SCP-939 from the SCP Wiki", "scp-wiki.wikidot.com/scp-939  ·  CC BY-SA 3.0"], design, tail=1.4, card_pad=0.5)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "scp939/audio.wav", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-ar", str(SR), "scp939/audio_n.wav"], check=True)
os.replace("scp939/audio_n.wav", "scp939/audio.wav")
