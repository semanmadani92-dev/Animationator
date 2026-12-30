#!/usr/bin/env bash
# Able's voice is designed from a description (not a real person), then every Able line is cloned from that one ref so it stays the same voice.
# D-4172's lines are cloned from this project's own designed refs.
cd "$(dirname "$0")"
[ -f able_ref.wav ] || ~/llvenv/bin/python /home/user/dclass-wt/toolkit/voice/tools/design_voice.py aref.txt able_ref.wav "A deep, low, calm man's voice in his late twenties, rough and quiet, slow and deliberate, weary and ancient, dangerous, almost a growl"
[ -f takes/09m_w2.wav ] || ~/llvenv/bin/python /home/user/dclass-wt/toolkit/voice/tools/clone_lines.py jobs.json takes
echo VOICES_DONE
