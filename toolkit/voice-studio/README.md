# Voice studio

Free AI voice lines for videos. Every voice is designed from a description, never cloned from a real person.

**To use it in another chat:**
- **Claude Code (any repo, cloud or computer):** copy this folder to `.claude/skills/voice-studio/` in that repo, then ask Claude to "make voice lines". Claude reads `SKILL.md`, runs `setup.sh` once, then `tools/speak.py`.
- **A claude.ai chat:** upload `voice-studio.zip` under Settings → Capabilities → Skills. The chat's sandbox usually can't download the ~8 GB of models, so it works best in Claude Code.

**What's inside:**
- `SKILL.md`: the instructions Claude follows.
- `setup.sh`: one-time install.
- `tools/speak.py`: makes lines (design or saved voice, 2 takes, best-take pick, trim, level).
- `tools/save_voice.py`: saves a new voice so it stays the same every time.
- `tools/align.py`: word timings for captions.
- `voices/`: 11 saved designed voices, including D-4172 from LastLightSCP.
- `examples/lines.json`: an example.

Speech: Qwen3-TTS (Apache 2.0). Take checking and timings: faster-whisper (MIT).
