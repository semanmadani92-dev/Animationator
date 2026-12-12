---
name: voices
description: Make designed character voice lines (fight lines, narrator lines) from a text description. It generates 2 takes per line, picks the take Whisper hears correctly, then trims and levels it to -16 LUFS. Use it whenever a video needs new spoken lines. Never clone a real person's voice.
---

# Voice lines

1. Write `LINES.json` in the scratchpad:
   ```json
   [{"name": "yuji1", "text": "So you're the one in all the pictures.", "style": "curious and unimpressed"},
    {"name": "yuji3", "text": "Black Flash!", "style": "shouting with full force"}]
   ```
   - `name` becomes the file name; the fight's `beats.json` "lines" use `<name>.wav`.
   - `style` is added to the base voice for that line (mood, volume, pace).
2. Run it in the background (the model loads once in about 10 s, then about 10–60 s per take on CPU):
   ```
   ~/llvenv/bin/python .claude/skills/voices/voices.py LINES.json OUTDIR "A teenage boy, about sixteen, bright and energetic, warm with a slight rasp, clear English" --takes 2
   ```
3. Read `OUTDIR/picks.txt`. A line marked `CHECK` was misheard: delete its `f_<name>_w*.wav` and rerun. Only missing takes get made.
4. Use `OUTDIR` as `VO_DIR` for `make_fight.sh` (fights). For D-class episodes, the narrator uses `clone_lines.py` with the episode's `jobs.json` instead: same voice every episode.

## Rules
- The voice comes from a description, never anyone's recording. Don't describe it as "sounds like <actor>".
- Keep lines short (under 3 s). Shouted lines can get lost under loud effects, so give them a gap in the sound design.
- Credit it as: "<character>'s lines are designed voices (Qwen3-TTS VoiceDesign), not anyone's real voice".
