# Fight kit: making a new vs fight faster

## The files
| File | What it does |
|---|---|
| `fight_template.py` | A working ~10 s fight. Copy it for a new fight and edit the **beat sheet** at the top. |
| `fightkit.py` | Shared helpers: camera framing, **autocam** fixes, the **spacing solver**, the glitch checks. |
| `beat_sfx.py` | The soundtrack, built from the fight's `beats.json` (hits, swishes, finisher, steps, voice lines). |
| `make_fight.sh` | One command per step: `check`, `motion`, `final`. |
| `vslib.py` | Rendering: fast defaults, on twos, motion preview, the camera-cut fix. |

## Move library (`moves/`)
60 better fight moves sit next to the pack clips in `K.clips()`:
- Real motion capture (`mc_*`): punches and combos, karate kicks, jump and spin kicks, blocks, flips, knockdowns and get-ups.
- Hand-keyed moves (`hk_*`): hit flinches and staggers, hand signs, and energy charge, blast and beam poses.

Feet are cleaned automatically (flat planted soles, no skating, toes on the floor; `moves/feet.py`). To chain moves smoothly use `M.Seq` (root motion: a fighter keeps the ground a move covers, seamless stance loop underneath).

Add `@anime` for anime timing (a snappy strike with a held impact). `moves/lib.py` `contact(name, style)` gives the frame the hit lands. See `moves/README.md` for the full list, and `moves/reel.py` for a showreel on any character.

## Making a fight
1. Copy `fight_template.py`, then edit the beat sheet: what happens, when, who hits whom, and how they react. Add the opponent's look and any special effects.
2. Run `bash make_fight.sh myfight.py OUT ~/jjk_models check`.
   - The solver places the opponent so every hit lands. You don't tune any gaps.
   - The script prints every glitch it finds. Fix them until it reports 0.
3. Run `bash make_fight.sh myfight.py OUT ~/jjk_models motion`.
   - This builds the sound and a small full-motion preview with sound: about 3 min for 10 s on twos.
   - Watch it before the long render.
4. Run `bash make_fight.sh myfight.py OUT ~/jjk_models final`.
   - This is the full render. Run it again after a restart and it picks up where it stopped.
   - Add `VS_TWOS=1` to render on twos, which takes about half the time.
5. Captions, cold open and credits: `edit.py`, the same as the existing `*_finish.sh` scripts.

## What's automatic now
- **Spacing:** `fk.solve_spacing` bakes, measures how far each strike falls short, moves the opponent, and repeats (usually 2–3 passes).
  - A punch is measured along the fight axis.
  - A sweep (`"hand_l+hand_r"`, such as a claw or a slash) is measured by how close it passes.
  - A strike counts on whichever body part is nearest: head, chest or shoulders.
  - A strike whose miss stops shrinking keeps its best spot instead of being pulled inside the body.
- **Cameras:** `fk.autocam` wraps the shot list and fixes three things:
  - A shot that barely moves gets a slow push-in.
  - A camera inside a body gets pushed out.
  - When a face would leave the frame, the camera backs off. It eases within the shot and never jumps across a cut.
- **Opponents use the kit too** (first in `yuji_vs_1471.py`):
  - `vslib.bake_feet(rig, layers, path, end, active=...)` runs the feet pass on any rig, not only the hero, so the monster's feet stay planted.
  - The striking limb is found at the hit frame (the one furthest out along the fight axis), so combos and mirrored moves aim with the right hand or foot.
  - Monster clips: the strike frame is the peak hand speed, and walk speed is measured from the clip, so nothing slides.
  - Wide strikes (kicks, hooks): the opponent side-steps (`YOFF`) into the line of the swing, then spacing is solved again.
  - Monster hit reactions come from the move library (`hk_react_*`, `hk_stagger`), blended in and out.
- **Checks** (`fk.*`): hits, the energy attack leaving the hand, teleports, feet, bodies overlapping or crossing, framing, the camera inside a body or under the floor, and 20 still frames.
- **Rendering** (`vslib.render(..., shots=[first frames])`):
  - 4 samples, with the scene kept loaded between frames. That's 15% faster than 6 samples and looks the same (SSIM 0.99).
  - Frames on disk are skipped, so a restart resumes.
  - `VS_TWOS=1`: every other frame of each shot, counted from the cut, with holds in between.
  - The frames on each side of a cut are re-rendered without motion blur, automatically. There's no separate pass any more.
  - `motion` mode: 270×480, 2 samples, every frame, at about 0.8 s a frame. It writes `<prefix>_motion.mp4` with frame numbers and sound (`VS_AUDIO`).

## Measured (this machine: 4 CPU cores, no graphics card)
| Setting | Time per frame | Looks the same? |
|---|---|---|
| 6 samples (Sukuna vs 035 final) | 9.8 s | — |
| 4 samples + scene kept loaded | 8.3 s | yes (0.99) |
| Compositor motion blur | 12.2 s | no (0.92–0.97): not used |
| EEVEE on the CPU | ~95 s | not used |
| Motion preview | 0.8 s | preview only |

## Helper machines (split the final render)
**Default for every final render (the user's choice):** split it across 4–5 helper sessions on the Haiku model, not one local render.
The environment's setup script installs Blender and the models. The environment saves that setup, so a new helper is ready in about 30 s.
1. **Build once, here:** `~/blendervenv/bin/python helpers.py prep SCRIPT ~/jjk_models JOB`.
   - Builds the scene (models, spacing, baking: about 6–7 min) and saves it as one file, about 40 MB, with textures packed in.
   - Uploads it as `JOB/scene.blend` to the private scratch dataset.
2. `helpers.py split SCRIPT END 5`: prints 5 frame ranges with even work.
3. Each helper runs `helpers.py part SCRIPT /root/jjk_models A-B JOB`.
   - If `JOB/scene.blend` exists, the helper opens it (about 5 s) and renders right away. Otherwise it builds the scene itself, the old way.
   - It renders its keys plus the cut frames in its range, then uploads a tar.
4. Back here: `helpers.py gather JOB OUT/frames`, then `make_fight.sh ... final` (it only fills the held frames), then `helpers.py clean JOB`.

`render_blend.py SCENE.blend MODE OUT [range]` renders any saved scene directly. It gives the same frames as the script (SSIM 1.00).
A Haiku helper makes the same frames as any other session: Blender draws them, not the agent.

**Check where helpers really run.** On Dec 15 2026 the 5 "remote" Haiku helpers all started on this same 4-core machine (memory hit 14/15 GB, two renders died). After starting helpers, run `pgrep -af render_blend`: if they are local, keep at most 2-3 renders at once (each takes about 3 GB) and render the rest here with `VS_TWOS=1 render_blend.py SCENE.blend final OUT/frames A-B` (finished frames are skipped). A 960-frame fight took about 1 h 50 min that way.

## Rebuilding the sound library (`~/sfx_cc0`) on a fresh machine
The OpenGameArt CC0 packs aren't in git. From `~/sfx_cc0` (Dec 20 2026):
```
B=https://opengameart.org/sites/default/files
curl -sLo s.zip $B/100-CC0-SFX_0.zip && unzip -q s.zip -d sfx100
curl -sLo c.zip $B/80-CC0-creature-SFX_0.zip && unzip -q c.zip -d creature
curl -sLo w.zip $B/swishes.zip && unzip -q w.zip -d swish
curl -sLo h.7z $B/independent_nu_ljudbank-hits_and_punches.7z   # extract into hits/ (pip install py7zr)
```
`scp939.glb` (the dogs) comes from the scratch dataset: `helpers.fetch_assets(~/jjk_models)`.

## Extra limbs (`megumi_vs_2521.py`)
- Long limbs: key pose-bone scale (0.85, 1.3, 0.85) on the arm bones after `L.bake`; the keyed scale wins over the clips.
- Extra arms: a NURBS curve per arm (5 points + 3 finger splines) with a bevel, every point keyed per frame. The hand goes to targets through weighted events (reach, swat, grab), and the hanging hands trail a lagged shoulder so they swing instead of snapping.
- A black creature needs a rough material with low specular (0.9 / 0.08), or the area lights turn it grey.

## Small props that fight (`sukuna_vs_1048.py`)
- `Bear`: a 33 cm toy from empties and one mesh per part, posed by code every frame (`pose`: walk phase, arms, hop, lean). Kinds: fur, ears, scrap metal, and the Sukuna copy. Contacts are exact because its path is built from the hero's tracked hand and foot at the hit frame; no spacing solver needed.
- `Bear.pieces(planes)`: cuts the whole toy into closed chunks. `fly(...)`: throws anything ballistically, with bounces, and keys only the frames it moves.
- `skin_points(n)`: spread-out points on the hero's skin with their bone, for things that grow on him (`K.attach` before `H.drive`).
- His ear is its own island in the head mesh, so it can be split off and hidden.
- Small opponents: don't fit the whole path into a wide shot (the hero gets tiny); frame the hero plus the contact point and let the toy leap in from outside the frame.

## Code-posed creatures (`gojo_vs_178.py`)
- `pose_ent(...)`: a tall biped from separate parts (spine lean, two-bone IK arms and legs, neck stretched to a point, three claws a hand). No rig, so hands and heads go exactly where the beat needs them. `set_keys` writes the keys in bulk: 12 creatures build in seconds.
- Red / blue 3-D fringe with no extra geometry: emission from dot(normal, camera right), with the camera's right keyed per frame (the shader's own World-to-Camera transform gave wrong results between frames).
- "Two pictures become one body": red and blue additive copies share the action and are parented to two empties that slide together or apart.
- Something over OUR view (glasses, a mask): parent flat boxes with see-through tinted panes to the camera, 0.3 m in front.
- Turning a hero in place: rotate `SEQ.carry(t)` by the fight direction, not by the current yaw, or he swings round the origin.
- Speed: save the scene once (`VS_SAVE_BLEND`), run `check` next to it, then render the motion preview from the .blend in 3 ranges at the same time.
- Dec 24 2026: 4 "remote" Haiku helpers landed on this same machine again. Test it in the helper's first step (does a scratch file of the main session exist?) before it renders anything.

## A big four-legged opponent (`gojo_vs_023.py`)
- The dog: rigid parts with ~25,000 bent fur strands (`fur`, `strands`: one mesh per part, combed along a flow direction). Looks shaggy up close and costs almost nothing to render (about 9 s a frame, 2 renders at once).
- Motion is a table of parameters over time (`key(t, x=..., neckP=..., jaw=...)`; a value holds until 14 frames before its next key; `slow=True` eases all the way, so give it a start key first). `aim(t, head point, target)` solves the neck and the body position, so bites, punches and kicks land exactly.
- Paws are planted in the world per step (`plant`), for walk and gallop, so nothing slides.
- `burn(...)`: a hole burning open in a wall that the dog walks through (soot, glowing rim, black inside). Keep the discs in front of trims and signs.
- Test only the motion maths first (cache Gojo's track, run the parameter table): 5 s instead of a 60 s scene build.
- Small `burst(...)` balls hide the contact at final quality: below size 0.5 they are light only.
- Save `VS_SAVE_BLEND` files and `OUT` to a folder OUTSIDE the repo (they contain the fan model), and `git add` files by name, never the whole folder.
- Dec 26 2026: a "remote" Haiku helper landed on this same machine again. Two local renders of 230 frames each took 95 min.

## Smoke bodies, a bird and lightning (`megumi_vs_280.py`)
- `shadow_mat`: one material that goes from solid to smoke by the object's colour alpha (`Object Info > Alpha`), with moving noise and a height fade (no legs). Key `obj.color` in bulk for the body and all limbs.
- `Wisp` spheres (soft edge from Layer Weight, same alpha trick) curl off it, blow out on a hit and gather when it re-forms.
- `pose280`: a NURBS body plus IK arms and 5 three-part fingers a hand; `behave(t)` blends hand targets with `go(weight, points, directions)`.
- `nue(t)` + `leaf` feathers: a bird from ~120 parts, wings on two hinges a side. `bolt(...)`: jagged arcs with a new shape every 2 frames; keep them out of close-ups.
- A hero who turns: add up `SEQ.carry` steps rotated by the yaw of that moment (`POS`), so he turns in place.
- Bulk keys in Blender 5: an object and its data can share one action. Use `strip.channelbag(anim_data.action_slot)`, not `channelbags[0]`.
- Build + check 70 s; motion preview from the saved .blend in 4 ranges: about 6 min. Dec 28 2026: a "remote" Haiku helper was this same machine again; final rendered here, 3 ranges at once.

## Crowds, bodies and an endless set (`gojo_vs_3008.py`)
- `dress(ob)`: the CC0 mannequin's separate shells become one smooth skin (voxel remesh 13.5 mm, weights from the 6 nearest points, hands kept), clothes painted by vertex colour. Smoothing the shells without the remesh opens gaps.
- `Staff(name, kind)`: too tall / too short bodies. Every bone `inherit_scale = "NONE"`, then a stretch per bone: no shear. The strike's hand is measured per kind, so each hand stops exactly on Infinity.
- Legs run on distance covered (`stride` measured from the clip): walk and sprint at any speed, no sliding.
- A horde: 4 running rigs copied 19 times under empties. A standing crowd: posed meshes frozen once and instanced, moved closer only while the lights blink off.
- Endless store: 6 rack meshes instanced on a grid; lamps are one mesh whose brightness is the object colour (`emission_sampling = "NONE"`), switched off bank by bank. Holes for Purple: a boolean copy of 3 racks, swapped in as the ball passes.
- Fight moves carry the hero sideways: put him back at a cut (`SHIFT`, with `cuts=` in `H.drive`).
- Memory: a render of this scene takes about 3 GB. Three at once are fine, but not next to the voice model (8 GB): that killed a render.
- Dec 30 2026: a "remote" Haiku helper was this same machine again (same `/proc/sys/kernel/random/boot_id`).
