---
name: pair
description: Make a "pair" for this project: one SCP D-class episode (three.js, narrated by D-4172) plus one anime character vs that SCP fight (Blender, over 30 s, glitch-checked). Use it when the user says "make a pair", "another pair", or asks for an SCP episode plus a fight. It holds the order of work and the user's standing rules, so nothing is re-derived after a context summary.
---

# Make a pair

## 0. Standing rules (the user's: always apply them)
- **Answers:** short and skimmable (the user has ADHD). Send every finished video with SendUserFile.
- **Branches:**
  - Episodes: `dclass-episodes` in `/home/user/dclass-wt` (a worktree).
  - Fights and kit: `anime-vs-scp` in `/home/user/Animationator`.
  - Commit and push before ending a turn. No PRs unless asked.
- **Commits:** never commit fan models. Finished videos are committed so Windsor can upload them from a public raw GitHub link (the user approved this): episode mp4s on dclass-episodes, fight final cuts in `samples/anime/videos/` on anime-vs-scp. Never make temporary public links elsewhere.
- **Posting:** use the Windsor.ai connector (YouTube, channel LastLightSCP, `upload_video` from the raw link). The free plan allowed 1 upload a day until Dec 29 2026; on Dec 30 it answered "1 upload a week", reset Monday 00:00 Pacific. Finished videos that could not be uploaded are in `pending` in `.claude/autopost.json`. The write tools (upload, reply) take account `191149`, not the `UC...` id that get_data returns.
- **Credit the SCP article** (CC BY-SA 3.0, with author and link) in the end card or credit line, and in `samples/anime/CREDITS.md`. Never use the original SCP image.
- **Voices:** designed or project voices only; never clone a real voice.
- **Fights:**
  - Over 30 s, with something happening all the time.
  - Hit reactions fit the hit: flinch, guard or stagger. Only big hits knock down.
  - Sounds are not weird or too loud.
  - The glitch check reports 0 problems.
- **Final fight renders:** split across 4–5 helper machines on Haiku (see `samples/anime/FIGHTKIT.md`, "Helper machines").
- **Waits:** background jobs under 2 h; foreground wait loops under 10 min. If the worker restarts, restart renders: they resume.

## What works on the channel (LastLightSCP analytics and comments, Nov 22 - Dec 28 2026; last weekly review Dec 28)
Re-check with Windsor (fields video_title, views, engaged_views, average_view_percentage, likes, subscribers_gained; last_30dT) and update this section when the numbers change.
- **Views sit at 1.2k-1.5k per video**, with about 0-4 subscribers each (new subscribers have slowed since Dec 19: mostly 0-2). Break-outs are all fights: Sukuna vs 1048 (2.1k, 71% watched), Gojo vs 939 (2.1k, 78%), Sukuna vs 035 (2.0k, 69%). Keep alternating.
- **Fights by hold:** Megumi vs 2521 (89%, 35 s average) and Gojo vs 009 (86%) are the best so far; Sukuna vs 999 and Gojo vs 939 78%. Weaker: Gojo vs 178 62%, Yuji vs 1471 57%, Sukuna vs 006 54% (a passive or healing SCP is less of a fight). Goku/Naruto fights hold about 50-70%. The best ones make the SCP's rule beat the hero at the end.
- **Episodes by hold:** SCP-009 (68%) and SCP-006 (63%): one simple visual rule. SCP-1048 57%, SCP-178 56%, SCP-1471 49%, SCP-2521 47%, SCP-035 47% (too much setup, or a rule that has to be explained). SCP-939 gained the most subscribers (+7).
- **Lowest recent views:** the SCP-178 episode (540; it went public on Christmas Eve, so don't blame the format on one number). The early explainer-style videos got 10-70 views: never go back to that style.
- **Titles that work:**
  - Fights: "<Hero> vs SCP-XXX: <twist> <emoji> #shorts" or "<Hero> Tried To <verb> SCP-XXX... <result> 💀 #shorts".
  - Episodes: first person with a threat, e.g. "One Red Drop Hit My Wrist... Now I'm Freezing 🥶 | SCP-009 #shorts".
  - Keep them short, with one emoji and #shorts.
- **Length:** fights about 30 s; episodes 30-40 s. Something must happen every second. People leave during slow setup.
- **Lore accuracy is the main complaint:**
  - "This is not a scp 096" (on Naruto vs 096).
  - On Sukuna vs 035: "035 would've manipulated Sukuna into wearing it... it won't just walk forward mindlessly".
  - So before the script, write down the SCP's 3 defining traits from its article (how it looks, how it attacks or harms, its special rule), and make each one visible on screen. The SCP fights with ITS powers (possession, mimicry, a rule that can't be broken), never as a generic brawler. Harmless or passive SCPs (e.g. SCP-1471, which "has never hurt anyone") don't trade punches: build the fight around their rule, and let the hero lose to it or outsmart it.
  - Match its look to the article (shape, size, colour).
  - The hero must look right as well: on Sukuna vs 1048 a viewer wrote "That is NOT sukuna bruh" (Yuji's model). Its video still got the most views (2.1k). Before the next Sukuna fight, make his markings, eyes and hair clearly Sukuna.
  - The hero's powers must be right too: on Gojo vs 009 a viewer wrote "red and blue is not cold or heat, is push and pull" (Blue pulls/attracts, Red pushes/repels).
- **Viewers ask lore questions** ("Does he double when it gets killed?") and request SCPs. End on a twist or open question so they comment. Requests: make the most-asked ones first and credit the requester.
- **Relatable hooks get comments:** the SCP-1471 "free app, free friend" episode got 3 joke comments in a day. A twist that puts the viewer in it ("you're mostly water") works.
- **Rule SCPs make viewers play along** ("Scp 2521 (see? I survived)"), and they like links between videos ("I kind of meant 006 to heal D-4172 from 009"). Callbacks to earlier episodes are worth a line.
- **The request queue is empty** (682, 049, 999, 457, 009, 006 and 023 are all made). One viewer, @Blazing-e7z, makes most requests and comes back for each one: keep crediting them. Ask for requests in the end card or pinned comment.
- **Viewers want both formats:** "make some videos like this and some like ur old content". Keep alternating episode and fight.

## 1. Pick the SCP and the fighter
- **The SCP:** pick one with a clear visual hook and a twist that works on screen (it's only seen in photos, it copies, it can't be looked at...). Check that it's not done yet: `ls /home/user/dclass-wt/last-light/kit3d`.
- **The fighter:** one with a model in `~/jjk_models` (Yuji, Gojo, Megumi; Sukuna uses Yuji's model) whose powers answer the SCP's twist.
- Make tasks for both and track them.
- Do the lore check from the section above before writing anything.

## 2. The episode (`/home/user/dclass-wt/last-light/kit3d/<scpNNN>`)
Follow `HANDOFF.md` there.
- **Script:** `script.json`, about 8–10 lines and about 40 s, in the hook format. Cold open on the scariest frame. The first line states the danger in 6 words or fewer. The end loops back to the opening.
- **Voice:** `jobs.json` → `clone_lines.py` (2 takes per line, using the terrified/nervous refs in `../scp173/refs`) → `prep_takes.py` → `build_audio.py` (it picks takes with Whisper and writes `tl.json` and `audio.wav`).
- **Scene:** start `index.html` from the newest episode. Check stills with `node shoot3d.js <ep> stills:t1,t2,...` and look at every one.
- **Render and check:**
  - `node shoot3d.js <ep> <ep>/<ep>_raw.mp4`, then encode with x264 crf 25.
  - Run the **watch** skill on the mp4 and fix anything wrong (bad framing, a character out of shot, something hidden).
- **Ship:** add it to the episode list in `HANDOFF.md`. Commit everything except the raw mp4 and `st_*.png`. Push, then send the mp4.

## 3. The fight (`/home/user/Animationator/samples/anime/<hero>_vs_<NNN>.py`)
Start from the newest fight (`yuji_vs_1471.py`) or `fight_template.py`. Read `FIGHTKIT.md` and `moves/README.md`.
- **Moves and opponent:**
  - Hero strikes come from the move library through `M.Seq` (root motion, auto-mirror and blends are automatic).
  - Give the opponent the feet pass (`K.bake_feet`), measured strike peaks and walk speed, side-steps for wide strikes, and library hit reactions.
- **Voice lines:** use the **voices** skill (3 short lines).
- **Glitch check:** `bash make_fight.sh F OUT ~/jjk_models check`. Fix things until it reports 0 problems. Never loosen a check just to pass it.
- **Preview:** `VO_DIR=... bash make_fight.sh F OUT ~/jjk_models motion`, then run the **watch** skill on the preview.
  - Things to check: dead stretches with nothing happening, the twist being visible, props readable, the ending landing.
  - Preview frames are cached: delete the changed frame range before re-running.
- **Look check:** run the **lookcheck** skill on 3 frames before the final render (colours, materials, effects).
- **Final:** render on helper machines (`helpers.py prep/split/part/gather`), then `make_fight.sh ... final` to fill held frames, then the `<fight>_finish.sh` cut (captions over 2 lines when long, cold open, credit line).
- **Check the cut:** run the **watch** skill on the final cut and look at every glitch flag.
- **Ship:** CREDITS.md entry, notes for anything new in `FIGHTKIT.md`, commit (scripts only), push, send the video.

## 4. Wrap up
- Use the **thumbnail** skill for both videos.
- Give a short summary per video: length, what's new, one title idea and a description with credits.
