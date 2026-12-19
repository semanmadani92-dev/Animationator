---
name: voice-studio
description: Make spoken voice lines for videos, games or stories with free, local AI voices (Qwen3-TTS, Apache 2.0). It can design a new voice from a text description, or clone one of the kit's saved designed voices so a character sounds the same every time. It makes 2 takes per line, picks the take Whisper hears correctly, then trims and levels it to -16 LUFS. Use it whenever the user wants narration, character lines or any voiced audio. Never clone a real person's voice.
---

# Voice studio

## Setup (once per machine, about 5-10 min)
```
bash setup.sh                      # venv in ~/voicevenv: qwen-tts, faster-whisper, librosa, ffmpeg
```
- **Needs:** Python 3.10+, about 8 GB of disk and about 10 GB of RAM, and internet access to pypi.org and huggingface.co (the models download on first use).
- **Speed:** a CPU is fine (about 10-60 s per take after a 40-100 s model load). A GPU is used automatically when present.
- **Where it can't run:** a sandbox without that internet access or memory. Tell the user it needs a full machine, such as a Claude Code cloud session.

## Make lines
1. Write `LINES.json`. Each line has a `name`, the `text`, and ONE voice choice:
   ```json
   [{"name": "intro", "text": "Don't install the MalO app.", "voice": "dclass_terrified_1"},
    {"name": "boss1", "text": "You again?", "design": "A gruff old pirate, deep and raspy", "style": "annoyed"},
    {"name": "hero1", "text": "Black Flash!", "design": "A teenage boy, bright and energetic", "style": "shouting with full force"}]
   ```
   - `"voice"`: a saved voice from `voices/voices.json`. It's cloned from its reference take, so it's the same voice every time. Use this for recurring characters.
   - `"design"`: a new voice from a description: age, gender, tone, accent, mood.
   - `"style"`: added to a designed voice for one line (whispering, shouting, crying...).
   - Optional per-line `"takes"`.
2. Run it in the background:
   ```
   ~/voicevenv/bin/python tools/speak.py LINES.json OUTDIR --takes 2
   ```
3. Read `OUTDIR/picks.txt`. Each `<name>.wav` is the best take: trimmed, -16 LUFS, 44.1 kHz.
   - A line marked `CHECK` was misheard: delete its `f_<name>_w*.wav` and rerun. Only missing takes get made.
   - Made-up words and names (e.g. "MalO" heard as "Molo") cause false CHECK flags: compare by ear or meaning.
   - Designed voices drift a little between lines. For a character with many lines, save the voice first (below) and use `"voice"`.

## Saved voices (all designed, none is a real person)
| Name | Sounds like |
|---|---|
| `dclass_nervous_1`, `dclass_nervous_2` | D-4172, the LastLightSCP narrator: hushed, scared whisper (calm lines) |
| `dclass_terrified_1`, `dclass_terrified_2` | D-4172, terrified and near tears (scary lines) |
| `lastlight_whisper` | breathy near-whisper narrator |
| `narrator` | hyped teenage storyteller |
| `mark` | dry, deadpan teenage boy |
| `reginald` | booming, dramatic knight |
| `vexmore` | sinister villain with an evil laugh |
| `bumblewick` | wobbly, absent-minded old man |
| `grub` | squeaky, panicky goblin |

**Save a new voice:**
```
~/voicevenv/bin/python tools/save_voice.py NAME "description" "A sample sentence of 10-15 seconds." --takes 3
```
Pick the best candidate (`voices/NAME_tN.wav`; check them with Whisper or listen), then keep it:
```
~/voicevenv/bin/python tools/save_voice.py NAME --keep N
```

## Captions: word timings
`tools/align.py SCRIPT.json AUDIO_DIR OUT.json` gives per-word start and end times for subtitles. SCRIPT.json is `{"lines": [{"id": ..., "text": ...}]}` and AUDIO_DIR holds `<id>.wav`.

## Rules
- Only designed voices, or clones of the kit's saved designed voices. Never clone a recording of a real person, and never describe a voice as "sounds like <actor or celebrity>".
- When publishing, credit it as: "Voices are designed AI voices (Qwen3-TTS), not real people."
- Keep lines short (under about 3 s each) for punchy videos. Shouted lines get lost under loud sound effects, so leave them a gap.
