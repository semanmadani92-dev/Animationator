---
name: lookcheck
description: Before any long final render of a fight, render 3 frames at full final quality and look at them. The motion preview uses cheap settings that hide colour, material and lighting problems: once a black creature rendered grey and cost a 26-min re-render. Use it right before `make_fight.sh ... final`, and again after any change to materials, lights or effects.
---

# Look check (about 4 min: scene build + 3 frames)

```
bash .claude/skills/lookcheck/lookcheck.sh samples/anime/MYFIGHT.py ~/jjk_models OUT "F1,F2,F3"
```

Pick 3 frames:
- a close two-shot during a hit
- the darkest moment
- the ending or the biggest effect

Then read `OUT/lookcheck.png` and check:
- Each character's colours match the design: black stays black, skin isn't grey, nothing is washed out.
- Faces and bodies can be read against the background (rim light, contrast).
- Effects (bursts, lightning, flashes) aren't blown out to flat white and don't cover the action.
- The motion blur looks natural.
- Props are lit and visible: phones, weapons.

If anything is off, fix it and rerun the look check. Then start the final render. Frames are written to `OUT/look`, so they never leak into the final frames.
