"""Make a NEW saved voice: design it from a description, then keep the take you like as its reference,
so every later line can be cloned in exactly the same voice.

    python tools/save_voice.py NAME "voice description" "A sample sentence of about 10-15 seconds." [--takes 3]

Writes voices/<NAME>_tN.wav candidates. Listen (or check them with Whisper), then keep one:
    python tools/save_voice.py NAME --keep N
which renames it to voices/<NAME>.wav and adds NAME to voices/voices.json.
The voice comes from a description: never describe a real person ("sounds like <actor>").
"""
import json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(HERE, "..", "voices")
args = sys.argv[1:]
if len(args) >= 3 and args[1] == "--keep":
    name, n = args[0], int(args[2])
    pend = json.load(open(os.path.join(V, f".{name}.json")))
    os.replace(os.path.join(V, f"{name}_t{n}.wav"), os.path.join(V, f"{name}.wav"))
    for f in os.listdir(V):
        if f.startswith(f"{name}_t") and f.endswith(".wav"): os.remove(os.path.join(V, f))
    os.remove(os.path.join(V, f".{name}.json"))
    reg = json.load(open(os.path.join(V, "voices.json")))
    reg[name] = {"voice": pend["voice"], "wav": f"{name}.wav", "text": pend["text"]}
    json.dump(reg, open(os.path.join(V, "voices.json"), "w"), indent=1, ensure_ascii=False)
    print(f"saved voice '{name}': use \"voice\": \"{name}\" in LINES.json"); sys.exit()

name, desc, text = args[0], args[1], args[2]
takes = int(args[args.index("--takes") + 1]) if "--takes" in args else 3
import torch, soundfile as sf
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(os.cpu_count() or 4)
dev = "cuda:0" if torch.cuda.is_available() else "cpu"
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map=dev,
                                  dtype=torch.bfloat16 if dev != "cpu" else torch.float32, attn_implementation="sdpa")
json.dump({"voice": desc, "text": text}, open(os.path.join(V, f".{name}.json"), "w"))
for t in range(1, takes + 1):
    t0 = time.time()
    wavs, sr = m.generate_voice_design(text=text, language="English", instruct=desc)
    sf.write(os.path.join(V, f"{name}_t{t}.wav"), wavs[0], sr)
    print(f"voices/{name}_t{t}.wav: {len(wavs[0]) / sr:.1f}s in {time.time() - t0:.0f}s", flush=True)
print(f"keep one with: python tools/save_voice.py {name} --keep N")
