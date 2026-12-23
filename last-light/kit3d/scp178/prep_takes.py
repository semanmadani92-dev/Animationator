"""Copy takes/<id>_wK.wav to <id>_wK.wav (silence trimmed). Narration only. Usage (from the kit3d dir): python scp2521/prep_takes.py"""
import glob, os
import librosa
import numpy as np
import soundfile as sf

SR = 24000
D = os.path.dirname(os.path.abspath(__file__))
for f in sorted(glob.glob(f"{D}/takes/*_w*.wav")):
    y, _ = librosa.load(f, sr=SR)
    y, _ = librosa.effects.trim(y, top_db=35)
    y = np.concatenate([np.zeros(int(.03 * SR)), y, np.zeros(int(.08 * SR))])
    sf.write(f"{D}/{os.path.basename(f)}", y.astype(np.float32), SR)
    print(os.path.basename(f), f"{len(y) / SR:.2f}s")
