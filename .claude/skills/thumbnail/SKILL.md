---
name: thumbnail
description: Make YouTube thumbnails for a finished video: it finds the best-looking frames, then adds big outlined title text. It writes a 9:16 thumbnail (Shorts) and a 16:9 one (regular uploads). Use it after a final cut, or when the user asks for a thumbnail or cover image.
---

# Thumbnail

1. Find candidates (about 30 s):
   ```
   ~/llvenv/bin/python .claude/skills/thumbnail/thumb.py VIDEO.mp4 OUTDIR --title "YUJI vs SCP-1471" --sub "IT'S STILL IN THE PICTURE"
   ```
   Read `OUTDIR/candidates.png` (the top 8 frames, numbered with their times).
2. Pick the frame that tells the story: the hit, the monster's face, the twist. Avoid frames that are blurry, blown out or have a caption across them. Rerun with `--at T`.
   - Add `--frames OUT/frames` to use the clean render frame without burnt-in captions (fights: 30 fps with a 0.7 s lead-in).
3. Read `thumb_916.png` and `thumb_169.png`. The title must be readable small: 2–4 big words, plus an optional short yellow subtitle.

## Rules
- No real people's faces. Don't use the original SCP artwork: use our own renders.
- Anime characters are fan content. The thumbnail shouldn't look like an official poster.
