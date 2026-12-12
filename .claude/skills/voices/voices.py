"""Designed voice lines, ready to drop into a video: generate takes, pick the best by ear (Whisper), trim, level.

    ~/llvenv/bin/python voices.py LINES.json OUTDIR "base voice description" [--takes 2]

LINES.json: [{"name": "yuji1", "text": "So you're the one in all the pictures.", "style": "curious and unimpressed"}, ...]
OUTDIR gets f_<name>_wN.wav (every take; reruns skip takes that exist), <name>.wav (the pick: trimmed,
-16 LUFS, 44.1 kHz) and picks.txt (what Whisper heard in every take, and which one won).
The voice is DESIGNED from a text description (Qwen3-TTS VoiceDesign): never anyone's real voice.
"""
import argparse, difflib, json, os, re, subprocess, sys, time
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("lines"); ap.add_argument("out"); ap.add_argument("voice")
ap.add_argument("--takes", type=int, default=2)
a = ap.parse_args()
L = json.load(open(a.lines)); os.makedirs(a.out, exist_ok=True)
P = lambda *x: os.path.join(a.out, *x)

todo = [(ln, w) for ln in L for w in range(1, a.takes + 1) if not os.path.exists(P(f"f_{ln['name']}_w{w}.wav"))]
if todo:
    import torch, soundfile as sf
    from qwen_tts import Qwen3TTSModel
    torch.set_num_threads(os.cpu_count() or 4)
    t0 = time.time()
    model = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map="cpu", dtype=torch.float32,
                                          attn_implementation="sdpa")
    print(f"model loaded in {time.time() - t0:.0f}s (once for all {len(todo)} takes)", flush=True)
    for ln, w in todo:
        t1 = time.time()
        desc = a.voice + (", " + ln["style"] if ln.get("style") else "")
        wavs, sr = model.generate_voice_design(text=ln["text"], language="English", instruct=desc)
        sf.write(P(f"f_{ln['name']}_w{w}.wav"), wavs[0], sr)
        print(f"  {ln['name']} take {w}: {len(wavs[0]) / sr:.1f}s of audio in {time.time() - t1:.0f}s", flush=True)

import librosa, soundfile as sf
from faster_whisper import WhisperModel
wm = WhisperModel("small.en", compute_type="int8")
norm = lambda w: re.sub(r"[^a-z0-9']", "", w.lower())
report = []
for ln in L:
    best = None
    for w in range(1, a.takes + 1):
        f = P(f"f_{ln['name']}_w{w}.wav")
        if not os.path.exists(f): continue
        y, sr = librosa.load(f, sr=None)
        heard = " ".join(s.text for s in wm.transcribe(librosa.resample(y, orig_sr=sr, target_sr=16000))[0]).split()
        r = difflib.SequenceMatcher(None, [norm(x) for x in ln["text"].split()], [norm(x) for x in heard]).ratio()
        report.append(f"{ln['name']} w{w}: match {r:.2f}, {len(y) / sr:.1f}s | {' '.join(heard)}")
        if best is None or r > best[0] + 0.02: best = (r, w, y, sr)       # ties go to the earlier take
    if not best: continue
    r, w, y, sr = best
    yt, _ = librosa.effects.trim(y, top_db=35)
    yt = np.concatenate([np.zeros(int(0.05 * sr)), yt, np.zeros(int(0.1 * sr))])
    raw = P(f"_{ln['name']}_raw.wav"); sf.write(raw, yt, sr)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "44100", P(f"{ln['name']}.wav")], check=True)
    os.remove(raw)
    flag = "" if r >= 0.85 else "   <-- CHECK: Whisper heard different words; regenerate (delete its takes, rerun)"
    report.append(f"  -> {ln['name']}.wav = take {w} (match {r:.2f}){flag}")
open(P("picks.txt"), "w").write("\n".join(report) + "\n")
print("\n".join(report))
