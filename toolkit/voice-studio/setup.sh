#!/usr/bin/env bash
# Installs the voice studio: Qwen3-TTS (speech), faster-whisper (take checking), librosa, ffmpeg.
#   bash setup.sh            -> venv in ~/voicevenv (about 5-10 min, about 8 GB with the models)
# Needs Python 3.10+, internet access to pypi.org and huggingface.co (the models download on first use).
set -e
V=${VENV:-$HOME/voicevenv}
command -v ffmpeg >/dev/null || (apt-get update -qq && apt-get install -y -qq ffmpeg) || echo "install ffmpeg yourself"
python3 -m venv "$V"
"$V/bin/pip" install -q --upgrade pip
"$V/bin/pip" install -q qwen-tts==0.1.1 transformers==4.57.3 soundfile faster-whisper==1.2.1 librosa numpy
echo "Ready. Try:  $V/bin/python $(dirname "$0")/tools/speak.py $(dirname "$0")/examples/lines.json /tmp/voice_test"
