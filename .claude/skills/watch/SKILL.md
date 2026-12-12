---
name: watch
description: Review a finished video (mp4) like a viewer would. Use it to check a render or final cut before sending it, or when the user asks you to look at or watch a video. It finds every cut and makes a sheet per shot, flags glitches (one-frame pops, sudden jumps, very short shots, black or frozen frames), measures loudness and loud spikes, and transcribes speech with timestamps.
---

# Watch a video

Run (about 1 minute for a 35 s video, on CPU):

```
~/llvenv/bin/python .claude/skills/watch/watch.py VIDEO.mp4 OUTDIR [--zoom 12.3 20.1] [--no-speech] [--cut 0.32]
```

Put OUTDIR in the scratchpad. Then read, in this order:

1. `OUTDIR/report.md`: shots, possible glitches, flashes, sound, speech.
2. `OUTDIR/overview.png`: the whole video at a glance (about 36 frames).
3. Every `glitch_NN.png`: the 2 frames before, the flagged frame, and 2 after. Decide for each one:
   - a real problem: a pop, a teleport or a missing blend
   - fine: an effect appearing or vanishing, or a quick cut
4. `shot_NN.png` for the shots that matter (fights: the hits and the ending).
5. `--zoom T` for every frame around a moment you want to see in motion (a hit, a transition).

## What the flags mean
- **pop:** one frame that differs from both its neighbours while they match each other. This is almost always a real glitch.
- **sudden change:** a big change inside a shot. It's a teleport, a missing blend, or an effect.
- **very short shot:** under 0.25 s. It's a quick cut, a pop, or an effect (a burst vanishing).
- **flashes** are listed on their own and are not glitches (camera flashes, impact frames).
- **frozen 0.5 s+:** usually a held end card. Inside the action, it means a stalled render.
- **Sound:**
  - Overall loudness should be about -14 to -16 LUFS, with the true peak below -0.1 dBFS.
  - "Loud moments" are 12 dB or more above the typical level: check that they aren't harsh.
- **Speech:** this is Whisper. Lines buried under sound effects can be missed (e.g. a shout over an explosion), and names get misheard.

## Notes
- Times are shown on every sheet as m:ss.ss (video time). The fight kit's captions use 0.7 s + frame / 30 to map render frames to video time.
- On-twos renders (every frame held twice) are handled: the holds are not counted as freezes or jumps.
- It needs `ffmpeg`, plus numpy, Pillow and faster-whisper (all in `~/llvenv`).
