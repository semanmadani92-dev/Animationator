# Start here (new chat)

Everything for the Last Light 3D episodes is in this folder and `../assets3d`.

## What's here
- **Narrator:** D-class prisoner D-4172 tells each SCP story in first person, scared whisper voice.
- **Episodes:** `scp173`, `scp096`, `scp087`, `scp682` (the lizard), `scp049`, `scp035`, `scp076` (Able, in the new hook format), `scp3008` (the infinite IKEA, the newest: an instanced warehouse that runs 80 m in every aisle with a camera crane over it, faceless staff from `makeStaff`/`staffAt` (recoloured mannequins with stretched arms, torso and hands and shortened legs, feet put back on the floor), an entrance that turns into shelves, light banks that die one by one, a furniture town with torches, an `EXIT` door placed anywhere; line 07 is the staff voice, pitched down and doubled in `prep_takes.py`), `scp280` (Eyes in the Dark: a black shape built in `make280`/`pose280`, a lathe body with `alphaHash` so it fades out above the floor and dissolves into smoke, IK arms with very long fingers, white eyes that show ONLY while it retreats from light, a flashlight with a visible beam in `shine`, a moth with eyespots), `scp023` (Black Shuck: a shaggy black dog posed by code, `makeDog`/`poseDog`: IK legs, instanced fur tufts, eyes, rubber eye plugs that heat up; a day counter, an autopsy scan with clipping planes that shows the ash inside, and a puddle reflection made from an upside-down copy of the dog under a hole in the floor), `scp178` (3-D Specs; white cardboard glasses, blue left and red right lens. The creatures are drawn only while the glasses are on: `lensOverlay` puts the glasses over our own view and shows the creatures only inside the lenses, `makeEntity`/`poseEntity` build and pose them with red/cyan 3-D fringes, three parallel cuts appear on a test subject, and the recording shows nobody there), `scp1048` (Builder Bear; the bear hugs his leg and draws a picture, a researcher wakes missing an ear, CCTV of the bear with SCP-1048-A, the ear bear's shriek grows ears over two guards, a hall of bears in the dark, the no-teddy-bears notice; bears are built from primitives in `makeBear`, ears with `makeEar`/`earCoat`, growths on people with `surface()`), `scp2521` (●●|●●●●●|●●|●; its file is pictures only, a doctor types one sentence and is taken with it, long black arms grip the doorframe, the narrator realises he has been describing it), `scp006` (Fountain of Youth; a healing spring under a fake chemical plant, the suit tears, the cut closes, a fake "toxic spill" alarm, then the incinerator), `scp009` (Red Ice; heat freezes it, cold melts it, any water it touches converts; red ice spikes grow over his hand), `scp1471` (MalO; a phone camera renders
  to a texture and a real mirror reflection are the only things that see the creature, which lives on render layer 1).
  Each has `index.html` (scene), `script.json` (lines), `jobs.json` (voice jobs), `takes/` (every voice take),
  `tl.json` (word timings), `build_audio.py` (mix), `audio.wav` (final mix) and the finished mp4.
- **Voice references:** `scp173/voice_refs/` (`nervous_*.wav`, `terrified_*.wav`, made with Qwen3-TTS VoiceDesign; not anyone's real voice).
  Jobs pick a tier per line: nervous for calm lines, terrified for scary ones.
- **Characters and props:** `../assets3d` (all CC0: Quaternius, Kenney).

## Setup in a fresh container
```
cd last-light/kit3d
bash setup.sh          # three.js, links, ffmpeg
bash setup.sh voice    # also Qwen3-TTS + faster-whisper (only to record new lines)
```

## Making an episode
1. `script.json`: about 8 lines, about 40 s.
2. `jobs.json` → `python ../../toolkit/voice/tools/clone_lines.py <ep>/jobs.json <ep>/takes` (2 takes per line, CPU, slow).
3. Pick the best take per line (whisper check for mispronounced words), then `python fake_tl.py` / timings → `tl.json`.
4. Copy `scp049/index.html` as a template; build the set; check with `node shoot3d.js <ep> stills:1,5,10`.
5. `python <ep>/build_audio.py ../kit` → `audio.wav`.
6. `node shoot3d.js <ep> <ep>_raw.mp4`, then `ffmpeg -i <ep>_raw.mp4 -c:v libx264 -crf 25 -preset slow -c:a aac <ep>_3d_dclass.mp4`.

Faster render (about 3 min for 30 s): run 4 parts at once with `RANGE=0-185 node shoot3d.js <ep> p0.mp4` and so on, join them with ffmpeg concat, then add `audio.wav`.

## Hook format (use for every new episode)
- Cold open on the scariest frame, with a sting.
- First line states the danger in 6 words or fewer.
- About 40 s total.
- The end loops back to the opening shot.

## Rules
- Credit the SCP authors in the end card and the description: "Based on SCP-XXX by <author>", link, CC BY-SA 3.0.
- Don't use the original SCP-173 image. Don't clone real people's voices.
- Low-poly look: render at 450×800, nearest-neighbour upscale, dither, grain (see `makeRetro` in `kit3d.js`).
- The user has ADHD: keep answers short and skimmable.
