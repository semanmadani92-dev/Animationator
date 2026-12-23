#!/usr/bin/env bash
# The mask's voice is designed from a description (not a real person), then every mask line is cloned from that one ref so it stays the same voice.
# D-4172's lines are cloned from this project's own designed refs.
cd "$(dirname "$0")"
[ -f mask_ref.wav ] || ~/llvenv/bin/python /home/user/dclass-wt/toolkit/voice/tools/design_voice.py mref.txt mask_ref.wav "A smooth, velvety man's voice in his forties, calm and charming, speaking softly and slowly, close to the ear, persuasive and quietly sinister, theatrical"
[ -f takes/08m_w2.wav ] || ~/llvenv/bin/python /home/user/dclass-wt/toolkit/voice/tools/clone_lines.py jobs.json takes
echo VOICES_DONE
