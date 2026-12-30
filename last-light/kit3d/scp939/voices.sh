#!/usr/bin/env bash
# narration takes (D-4172, cloned from this project's own designed refs), then the mimicked voice (a designed voice, not a real person)
cd "$(dirname "$0")"
[ -f takes/08m_w2.wav ] || ~/llvenv/bin/python /home/user/dclass-wt/toolkit/voice/tools/clone_lines.py jobs.json takes
for k in 1 2; do [ -f takes/05m_w$k.wav ] || ~/llvenv/bin/python /home/user/dclass-wt/toolkit/voice/tools/design_voice.py m05.txt takes/05m_w$k.wav "A young man in his twenties, weak and hoarse, hurt, pleading quietly from the dark, scared, close to tears"; done
echo VOICES_DONE
