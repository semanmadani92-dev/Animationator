# Move library

Fight moves for the mannequin rig. Every fight script gets them automatically through `vslib.clips()`, next to the pack's 88 clips. The heroes (fan models) receive them through the same retarget as the pack clips.

```python
A = K.clips()
L.clip(A["mc_roundhouse_r@anime"], t0)       # anime timing
L.clip(A["mc_roundhouse_r"], t0)             # real time
M.contact("mc_roundhouse_r", "anime")        # frame (from t0) where the kick lands; M = moves/lib.py
M.info("mc_roundhouse_r")["bone"]            # "ball_r": the part that lands it (for the spacing solver)
```

## Chaining moves smoothly (`lib.Seq`)
Use `Seq` to string moves together. It blends the way games do (root motion):
- each move plays in place, and the fighter is carried along by the blended travel of whatever is playing, so a stepping punch moves them forward for good instead of sliding back when it blends out;
- blends are smoothstep cross-fades, with a seamless fight stance (`mc_guard_box_loop`) looping underneath;
- `H.drive` then pins planted feet through every blend (see Feet below).

```python
s = M.Seq(A, H.src)                                  # base stance: mc_guard_box_loop (or base="mc_guard_karate_loop")
t = s.play("mc_lunge_punch@anime", 30)               # returns the frame the move ends
t = s.play("mc_roundhouse_r@anime", t - 3)           # start the next one ~3 frames early: smoother
hit = s.contact()                                    # contact frame of the last move played
H.drive(s.layers, s.path(lambda t: (x0, 0, 0, yaw)), END)
```
`combo.py MODEL.fbx OUT` renders a 10-move combo this way (add `old DATA_DIR` for the old blending, to compare).

**Mirrored moves.** Every move also exists done with the other side: `mc_lunge_punch_mirror`, `mc_roundhouse_r_mirror@anime` ... (built on demand: `M.get(A, key)`). `Seq.play` picks the move or its mirror, whichever starts in the stance the fighter is already in (`mirror="auto"`, the default; `mirror=False` plays exactly the key you gave). This is what stops the feet swapping places between moves. `M.stance(name)` gives where the feet are.

## Feet (`feet.py`)
Raw mocap feet curl their toes up, roll the ankles and hover. Every move is cleaned when it is built, and every fight again when it is baked (`H.drive`; `VS_FEET=0` turns that off):
- a foot is planted while its ankle is low and slow and the body is upright; planted feet are pinned in place, soles flat, with soft two-bone leg IK (no knee pops) bending the leg to fit;
- if the leg can't reach (a lunge), the foot rises onto its ball instead of hovering;
- a foot that would slide along the floor from one planted spot to the next (two moves with different stances) takes a quick little step instead (lift, arc, plant); the two feet never step at the same time;
- on the character, after the retarget, leg IK puts each ankle where the mannequin's is (scaled by hip height), so a model with different leg proportions doesn't slide either;
- toes keep their rest bend and lie flat when the ball of the foot touches the floor;
- in the air, ankles and toes stay within natural limits and are smoothed (mocap feet are unreliable upside down);
- `mocap.py` also removes one- and two-frame glitches (bones flipping 180 degrees and back).

## Where they come from
- **`mc_*`: real motion capture.**
  - Source: the CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu), in B. Hahne's BVH conversion. The data is free for research and commercial use.
  - `mocap.py` reads the BVH and copies each body part's rotation onto the mannequin. It turns the move so the strike faces the opponent (−Y), puts the feet on the floor, and adds a hand shape (CMU has no fingers).
  - The time ranges are listed in `catalog.py`.
- **`hk_*`: hand-keyed** in `keyed.py`. These are the things motion capture doesn't have:
  - Hit reactions (flinch and stagger only; no knockdowns).
  - Hand signs and energy poses, built with arm IK on a fighting stance.
  - Overlap (`keyed.overlap`): the spine, head and arms follow the keyed poses through damped springs, so they trail the body a frame or two and settle with a touch of overshoot instead of moving like a puppet.

## Timing styles
- **Real time** (`A[name]`): the motion as captured.
- **`@anime`:**
  - The wind-up is a little slower.
  - The last frames before the hit are squeezed.
  - The hit holds for 3 frames, then the follow-through hangs and settles.
  - `M.contact(name, "anime")` gives the new contact frame.

## Tools
| File | What it does |
|---|---|
| `mocap.py events TAKE.bvh` | One line per take: kicks, punches, time on the ground. Use it to find moves. |
| `mocap.py build catalog.py CMU_DIR [names]` | Builds the moves in the catalog into `data/`. |
| `keyed.py [names]` | Builds the hand-keyed moves. |
| `preview.py OUT [anime] names` | 12-frame contact sheets on the grey mannequin. Set `VIEW=front` for hand signs. |
| `reel.py MODEL.fbx OUT` | A labelled showreel of the moves on a character (Workbench, fast). `REEL=all` does every move and cuts one clip per move. |
| `combo.py MODEL.fbx OUT [old DATA]` | A 10-move combo chained with `Seq`, on a floor grid (sliding feet show). |
| `feet.py` | The foot clean-up (used by `mocap.py`, `keyed.py` and `H.drive`). |
| `readme.py` | Rewrites the table below. |

Getting the CMU BVH files (about 1 GB in total; the catalog needs about 150 MB):
`git clone --filter=blob:none --no-checkout https://github.com/una-dinosauria/cmu-mocap.git cmu`, then `git checkout HEAD -- data/135/135_07.bvh ...` for the takes in `catalog.py`.

## The moves
Frames are at 30 fps, real time. Contact is the frame the hit lands, or the moment a sign or pose is formed.

<!-- table -->
| Move | Kind | Frames | Contact | Lands with | What it is | Source |
|---|---|---|---|---|---|---|
| `hk_beckon` | taunt | 45 |  |  | beckons the opponent: right palm up, fingers curl twice | hand-keyed (Animationator) |
| `hk_blast_two_hand` | energy | 75 | 38 | hand_r | gathers energy at the right hip (frames 10-34), then pushes both palms forward at 38 and holds the beam | hand-keyed (Animationator) |
| `hk_block_hit` | react, block | 13 | 0 |  | takes a hit on the guard | hand-keyed (Animationator) |
| `hk_charge_orb` | energy | 51 | 10 |  | charges an energy ball between the hands (right palm up); hold, then throw with hk_orb_thrust | hand-keyed (Animationator) |
| `hk_finger_beam` | energy | 51 | 8 | hand_r | points the right index finger at the target (a beam from the fingertip) | hand-keyed (Animationator) |
| `hk_orb_thrust` | energy | 37 | 5 | hand_r | drives the charged orb forward with the right palm (starts from the hk_charge_orb pose) | hand-keyed (Animationator) |
| `hk_react_face` | react | 27 | 0 |  | flinch from a hit to the face: head snaps back, recovers to guard | hand-keyed (Animationator) |
| `hk_react_gut` | react | 29 | 0 |  | hit to the stomach: folds forward, knees dip, recovers | hand-keyed (Animationator) |
| `hk_react_side_l` | react | 25 | 0 |  | hit from the left: head and chest turn away | hand-keyed (Animationator) |
| `hk_react_side_r` | react | 25 | 0 |  | hit from the right: head and chest turn away | hand-keyed (Animationator) |
| `hk_sign_cross` | sign | 47 | 7 |  | two fingers of each hand crossed in front of the chest | hand-keyed (Animationator) |
| `hk_sign_dog` | sign | 51 | 8 |  | two-handed shadow-animal hand sign at the chest, held ~1 s | hand-keyed (Animationator) |
| `hk_sign_hands_together` | sign | 51 | 8 |  | palms together at the chest, fingers up and bent, held ~1 s | hand-keyed (Animationator) |
| `hk_sign_two_fingers` | sign | 51 | 9 |  | right hand by the face, two fingers raised | hand-keyed (Animationator) |
| `hk_stagger` | react | 37 | 0 |  | heavy hit: arches back and staggers, stays standing, back to guard | hand-keyed (Animationator) |
| `hk_x_block` | block | 41 | 5 |  | forearms crossed in front of the face | hand-keyed (Animationator) |
| `mc_backflip` | air, move | 59 |  |  | standing backflip | CMU 87_03 |
| `mc_backstep_punch` | punch, move | 76 | 48 | hand_l | walks backwards, then attacks with a punch | CMU 76_01 |
| `mc_big_strike_r` | punch | 41 | 19 | hand_r | big committed right strike | CMU 02_05 |
| `mc_block_r` | block | 37 | 17 | hand_r | right arm block | CMU 144_26 |
| `mc_box_l_r` | punch, combo | 40 | 13 | hand_l | boxing left then right (~11 frames apart) | CMU 14_01 |
| `mc_cartwheel` | move | 70 |  |  | cartwheel | CMU 144_01 |
| `mc_dive_roll` | move | 85 |  |  | run, dive and roll, run on | CMU 127_23 |
| `mc_fall_back` | fall | 73 |  |  | feet swept out, falls on the back (rug pull) | CMU 90_18 |
| `mc_fall_face` | fall | 82 |  |  | falls forward on the face | CMU 90_16 |
| `mc_flip_fall` | fall, air | 76 |  |  | back flip that twists and crashes down | CMU 90_12 |
| `mc_flurry` | punch, combo | 148 | 13 | hand_r | 9 alternating boxing punches, one every ~15 frames | CMU 80_10 |
| `mc_front_kick_l` | kick | 40 | 17 | ball_l | karate front kick, left | CMU 135_04 |
| `mc_front_kick_r` | kick | 41 | 17 | ball_r | karate front kick (mae geri), right | CMU 135_04 |
| `mc_getup_back` | getup | 223 |  |  | gets up from lying on the back | CMU 140_08 |
| `mc_getup_back2` | getup | 211 |  |  | gets up from the back (second take) | CMU 139_18 |
| `mc_getup_face` | getup | 206 |  |  | gets up from lying face down | CMU 140_01 |
| `mc_getup_side` | getup | 252 |  |  | gets up from lying on the side | CMU 140_03 |
| `mc_guard_box` | stance, loop | 52 |  |  | boxing guard, bouncing on the feet (between punches) | CMU 14_01 |
| `mc_guard_box_loop` | stance, loop | 46 |  |  | boxing guard, light bounce, seamless loop: the default fight stance (lib.Seq) | CMU 14_01 |
| `mc_guard_karate` | stance | 58 |  |  | karate ready stance | CMU 135_11 |
| `mc_guard_karate_loop` | stance, loop | 48 |  |  | karate ready stance, seamless loop | CMU 135_11 |
| `mc_haymaker_r` | punch | 43 | 20 | hand_r | wide right punch with the whole body | CMU 111_19 |
| `mc_high_kick_r` | kick | 40 | 18 | ball_r | high front kick, right | CMU 144_05 |
| `mc_jab_l` | punch | 22 | 10 | hand_l | quick left jab | CMU 144_13 |
| `mc_jump_kick` | kick, air | 49 | 23 | ball_r | running jump kick | CMU 75_16 |
| `mc_jump_kick_high` | kick, air | 52 | 25 | ball_l | high jump kick (scissor), left foot lands it | CMU 90_05 |
| `mc_jump_spin_kick` | kick, air | 56 | 23 | ball_l | jump with kick and spin | CMU 87_01 |
| `mc_kick_flip` | kick, air | 55 | 32 | ball_r | flip kick, stumbles on landing | CMU 85_07 |
| `mc_knife_block` | block | 38 | 19 | hand_r | karate knife-hand block (shuto uke) | CMU 135_10 |
| `mc_low_block` | block | 38 | 17 | hand_l | karate low sweep block (gedan barai), left | CMU 135_05 |
| `mc_low_kick_r` | kick | 37 | 17 | ball_r | low kick, right | CMU 143_24 |
| `mc_lunge_punch` | punch | 38 | 18 | hand_r | karate stepping punch (oi-zuki): travels forward | CMU 135_09 |
| `mc_one_two` | punch, combo | 43 | 13 | hand_l | boxing jab then cross (second hit lands ~15 frames later, right hand) | CMU 80_10 |
| `mc_punch_l_wide` | punch | 26 | 13 | hand_l | left punch, square stance | CMU 143_23 |
| `mc_punch_r_wide` | punch | 26 | 13 | hand_r | right punch, square stance | CMU 143_23 |
| `mc_roundhouse_l` | kick | 47 | 20 | ball_l | karate roundhouse kick, left leg | CMU 135_07 |
| `mc_roundhouse_r` | kick | 47 | 20 | ball_r | karate roundhouse kick (mawashi geri), right leg | CMU 135_07 |
| `mc_side_flip` | air, move | 58 |  |  | side flip / aerial | CMU 90_08 |
| `mc_side_kick_l` | kick | 43 | 19 | ball_l | karate side kick, left | CMU 135_11 |
| `mc_side_kick_r` | kick | 43 | 18 | ball_r | karate side kick (yoko geri), right | CMU 135_11 |
| `mc_spin_kick` | kick, air | 55 | 19 | ball_l | jump spin kick | CMU 88_06 |
| `mc_straight_r` | punch | 23 | 10 | hand_r | straight right from a high guard | CMU 144_21 |
| `mc_sword_l` | sword | 37 | 17 | hand_l | sword cut, left lead | CMU 02_07 |
| `mc_sword_r` | sword | 40 | 19 | hand_r | sword cut, right hand | CMU 02_08 |
