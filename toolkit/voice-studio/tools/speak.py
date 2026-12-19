"""Voice lines, ready for a video: generate takes, pick the one Whisper hears correctly, trim and level it.

    python tools/speak.py LINES.json OUTDIR [--takes 2] [--voice "description"] [--no-pick]

LINES.json is a list of lines. Each line has "name" and "text", plus ONE way to pick its voice:
  {"name": "intro", "text": "Hello there.", "voice": "narrator"}         a saved voice from voices/voices.json (cloned: same voice every time)
  {"name": "boss1", "text": "You again?", "design": "A gruff old pirate"} a new voice designed from a description
  {"name": "x", "text": "..."}                                            uses --voice (a saved voice name or a description)
Optional per line: "style" (added to a designed voice: "shouting", "whispering"...), "takes".

OUTDIR gets f_<name>_wN.wav (every raw take; reruns skip takes that exist), <name>.wav (the pick: silence trimmed,
-16 LUFS, 44.1 kHz) and picks.txt (what Whisper heard in each take, and which one won).
Voices are DESIGNED from descriptions or cloned from this kit's own designed voices. Never clone a real person.
"""
import argparse, difflib, json, os, re, subprocess, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
VOICES_DIR = os.path.join(HERE, "..", "voices")
SAVED = json.load(open(os.path.join(VOICES_DIR, "voices.json")))

ap = argparse.ArgumentParser()
ap.add_argument("lines"); ap.add_argument("out")
ap.add_argument("--takes", type=int, default=2)
ap.add_argument("--voice", default=None, help="default voice: a saved voice name or a description")
ap.add_argument("--no-pick", action="store_true", help="skip Whisper; take 1 wins")
a = ap.parse_args()
L = json.load(open(a.lines)); os.makedirs(a.out, exist_ok=True)
P = lambda *x: os.path.join(a.out, *x)


def how(ln):
    """('clone', saved) or ('design', description)"""
    v = ln.get("voice") or (None if ln.get("design") else a.voice)
    if v and v in SAVED and not v.startswith("_"): return "clone", SAVED[v]
    d = ln.get("design") or v
    if not d: raise SystemExit(f"line {ln['name']}: give it a 'voice' (saved name), a 'design' (description) or use --voice")
    return "design", d + (", " + ln["style"] if ln.get("style") else "")


todo = [(ln, w) for ln in L for w in range(1, ln.get("takes", a.takes) + 1) if not os.path.exists(P(f"f_{ln['name']}_w{w}.wav"))]
if todo:
    import torch, soundfile as sf
    from qwen_tts import Qwen3TTSModel
    torch.set_num_threads(os.cpu_count() or 4)
    dev = "cuda:0" if torch.cuda.is_available() else "cpu"
    dt = torch.bfloat16 if dev != "cpu" else torch.float32
    models = {}

    def model(kind):
        if kind not in models:
            models.clear(); import gc; gc.collect()                 # one model at a time: two don't fit in 16 GB
            t0 = time.time(); name = "Qwen/Qwen3-TTS-12Hz-1.7B-" + ("VoiceDesign" if kind == "design" else "Base")
            models[kind] = Qwen3TTSModel.from_pretrained(name, device_map=dev, dtype=dt, attn_implementation="sdpa")
            print(f"loaded {name} on {dev} in {time.time() - t0:.0f}s", flush=True)
        return models[kind]

    for ln, w in sorted(todo, key=lambda x: how(x[0])[0]):         # all takes of one kind per model load
        kind, v = how(ln); t1 = time.time()
        if kind == "design":
            wavs, sr = model("design").generate_voice_design(text=ln["text"], language="English", instruct=v)
        else:
            wavs, sr = model("clone").generate_voice_clone(text=ln["text"], language="English",
                                                            ref_audio=os.path.join(VOICES_DIR, v["wav"]), ref_text=v["text"])
        sf.write(P(f"f_{ln['name']}_w{w}.wav"), wavs[0], sr)
        print(f"  {ln['name']} take {w} ({kind}): {len(wavs[0]) / sr:.1f}s of audio in {time.time() - t1:.0f}s", flush=True)

import librosa, soundfile as sf
wm = None
if not a.no_pick:
    from faster_whisper import WhisperModel
    wm = WhisperModel("small.en", compute_type="int8")
norm = lambda w: re.sub(r"[^a-z0-9']", "", w.lower())
report = []
for ln in L:
    best = None
    for w in range(1, ln.get("takes", a.takes) + 1):
        f = P(f"f_{ln['name']}_w{w}.wav")
        if not os.path.exists(f): continue
        y, sr = librosa.load(f, sr=None)
        if wm:
            heard = " ".join(s.text for s in wm.transcribe(librosa.resample(y, orig_sr=sr, target_sr=16000))[0]).split()
            r = difflib.SequenceMatcher(None, [norm(x) for x in ln["text"].split()], [norm(x) for x in heard]).ratio()
        else:
            heard, r = ["(not checked)"], 1.0
        report.append(f"{ln['name']} w{w}: match {r:.2f}, {len(y) / sr:.1f}s | {' '.join(heard)}")
        if best is None or r > best[0] + 0.02: best = (r, w, y, sr)       # ties go to the earlier take
    if not best: continue
    r, w, y, sr = best
    yt, _ = librosa.effects.trim(y, top_db=35)
    yt = np.concatenate([np.zeros(int(0.05 * sr)), yt, np.zeros(int(0.1 * sr))])
    raw = P(f"_{ln['name']}_raw.wav"); sf.write(raw, yt, sr)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "44100", P(f"{ln['name']}.wav")], check=True)
    os.remove(raw)
    flag = "" if r >= 0.85 else "   <-- CHECK: Whisper heard different words. Delete its f_ takes and rerun to regenerate."
    report.append(f"  -> {ln['name']}.wav = take {w} (match {r:.2f}){flag}")
open(P("picks.txt"), "w").write("\n".join(report) + "\n")
print("\n".join(report))
