"""Watch a video the way a person would review it, as files Claude can read.

    ~/llvenv/bin/python watch.py VIDEO OUTDIR [--zoom T ...] [--no-speech] [--cut 0.3]

OUTDIR gets:
  report.md        everything below in one page: shots, glitches, loudness, transcript
  overview.png     one frame every N seconds, time-stamped (the whole video at a glance)
  shot_NN.png      each shot (cut to cut): 6 frames across it, time-stamped
  zoom_T.png       every frame for 0.5 s around time T (fast action, a hit)
  glitch_NN.png    the frames around each suspected glitch, before / at / after
"""
import argparse, json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"


def probe(v):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate:format=duration",
                                   "-of", "json", v], capture_output=True, text=True, check=True).stdout)
    vs = next(s for s in j["streams"] if s["codec_type"] == "video")
    n, d = vs["r_frame_rate"].split("/")
    return dict(w=vs["width"], h=vs["height"], fps=float(n) / float(d), dur=float(j["format"]["duration"]),
                audio=any(s["codec_type"] == "audio" for s in j["streams"]))


def frames(v, w, h, fps=None):
    """every frame (or fps-sampled) as small RGB arrays"""
    vf = (f"fps={fps}," if fps else "") + f"scale={w}:{h}"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", v, "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def grab(v, t, w):
    """one frame at time t, width w"""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", v, "-frames:v", "1", "-vf", f"scale={w}:-2",
                          "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    from io import BytesIO
    return Image.open(BytesIO(raw)).convert("RGB") if raw else None


def sheet(imgs, labels, cols, path, title=None):
    imgs = [i for i in imgs if i is not None]
    if not imgs: return
    w, h = imgs[0].size; rows = (len(imgs) + cols - 1) // cols; top = 34 if title else 0
    S = Image.new("RGB", (cols * w, rows * h + top), (16, 16, 16)); d = ImageDraw.Draw(S)
    try: f, ft = ImageFont.truetype(FONT, 18), ImageFont.truetype(FONT, 22)
    except OSError: f = ft = ImageFont.load_default()
    if title: d.text((8, 5), title, fill=(255, 255, 255), font=ft)
    for k, (im, lb) in enumerate(zip(imgs, labels)):
        x, y = (k % cols) * w, (k // cols) * h + top
        S.paste(im.resize((w, h)), (x, y))
        d.rectangle([x, y, x + 8 + 11 * len(lb), y + 24], fill=(0, 0, 0)); d.text((x + 4, y + 2), lb, fill=(255, 230, 0), font=f)
    S.save(path)


def ts(t): return f"{int(t // 60)}:{t % 60:05.2f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("out")
    ap.add_argument("--zoom", type=float, nargs="*", default=[], help="times (s) to see every frame around")
    ap.add_argument("--cut", type=float, default=0.32, help="scene-change threshold (lower = more cuts)")
    ap.add_argument("--no-speech", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True); V = a.video; I = probe(V); fps, dur = I["fps"], I["dur"]
    rep = [f"# Watch report: {os.path.basename(V)}", "",
           f"{I['w']}x{I['h']}, {fps:.2f} fps, {dur:.2f} s, {'with' if I['audio'] else 'no'} audio", ""]

    # --- every frame, small: cuts, glitches, freezes, black
    F = frames(V, 64, max(2, round(64 * I["h"] / I["w"] / 2) * 2)).astype(np.float32) / 255
    g0 = F.mean(axis=3); lum = g0.mean(axis=(1, 2))
    g = (g0 - lum[:, None, None]) / (g0.std(axis=(1, 2))[:, None, None] + 0.03) * 0.15 + 0.5   # brightness-normalised: a flash is not a cut
    g = np.clip(g, 0, 1)
    d = np.abs(np.diff(g, axis=0)).mean(axis=(1, 2))                    # d[i] = change from frame i to i+1
    hist = lambda x: np.histogram(x, 16, (0, 1))[0] / x.size
    H = [hist(x) for x in g]
    hd = np.array([np.abs(H[i + 1] - H[i]).sum() / 2 for i in range(len(H) - 1)])   # brightness-distribution change
    score = 0.5 * hd + 0.5 * np.clip(d * 4, 0, 1)
    med = np.array([np.median(score[max(0, i - 6): i + 7]) for i in range(len(score))])
    flat = g.reshape(len(g), -1); flat = (flat - flat.mean(1, keepdims=True)) / (flat.std(1, keepdims=True) + 1e-6)
    corr = (flat[1:] * flat[:-1]).mean(1)                              # picture similarity between neighbours: low at a cut
    cuts = [i + 1 for i in range(len(score)) if (score[i] > a.cut and score[i] > 3 * med[i] + 0.05) or (corr[i] < 0.55 and d[i] > 0.04)]
    cuts = [c for k, c in enumerate(cuts) if k == 0 or c - cuts[k - 1] > 3]
    n = len(g)
    bounds = [0] + cuts + [n]
    shots = [(bounds[k], bounds[k + 1] - 1) for k in range(len(bounds) - 1) if bounds[k + 1] - bounds[k] >= 2]

    # glitches: a frame (or 2) that differs from both neighbours while they match each other = a pop/flicker
    flashes = [i + 1 for i in range(n - 1) if lum[i + 1] - lum[i] > 0.12]
    pops = []
    for i in range(1, n - 1):
        if i in cuts or i + 1 in cuts: continue
        a_, b_ = np.abs(g[i] - g[i - 1]).mean(), np.abs(g[i + 1] - g[i]).mean()
        ac = np.abs(g[i + 1] - g[i - 1]).mean()
        if min(a_, b_) > 0.035 and ac < 0.4 * min(a_, b_): pops.append((i, min(a_, b_)))
    # jumps: a big change inside a shot that isn't a cut (teleports, a missing blend)
    moving = lambda w: np.median(w[w > 0.002]) if (w > 0.002).any() else 0.0          # on twos, half the diffs are 0: ignore them
    jumps = [(i + 1, d[i]) for i in range(len(d)) if (i + 1) not in cuts and d[i] > max(0.08, 4 * moving(d[max(0, i - 12): i + 13]))
             and not any(abs(i + 1 - c) <= 1 for c in cuts) and not any(abs(i - p) <= 1 for p, _ in pops)]
    black = [i for i in range(n) if lum[i] < 0.02]
    freeze, run = [], 0                                                 # identical frames for > 0.5 s (on-twos holds are 1 frame)
    for i in range(len(d)):
        run = run + 1 if d[i] < 0.0015 else 0
        if run == int(fps * 0.5): freeze.append(i - run + 1)

    rep += ["## Shots", "", f"{len(shots)} shots, average {dur / max(len(shots), 1):.1f} s. One sheet per shot: `shot_NN.png`.", ""]
    for k, (s, e) in enumerate(shots):
        t0, t1 = s / fps, e / fps
        rep.append(f"- shot {k + 1:02d}: {ts(t0)} to {ts(t1)} ({t1 - t0:.1f} s)")
        m = 6 if e - s >= 6 else e - s + 1
        tt = [(s + (e - s) * j / max(m - 1, 1)) / fps for j in range(m)]
        sheet([grab(V, t, 240) for t in tt], [ts(t) for t in tt], m, os.path.join(a.out, f"shot_{k + 1:02d}.png"),
              f"shot {k + 1}: {ts(t0)} - {ts(t1)}")
    step = max(1.0, round(dur / 36))
    tt = list(np.arange(0, dur, step))
    sheet([grab(V, t, 180) for t in tt], [ts(t) for t in tt], 12, os.path.join(a.out, "overview.png"), f"every {step:g} s")

    rep += ["", "## Possible glitches", ""]
    items = [(i, "pop (one odd frame)", v) for i, v in pops] + [(i, "sudden change (pop, teleport or an effect)", v) for i, v in jumps]
    for s_, e_ in shots:                                                # a "shot" under 0.25 s is often a pop or an effect, not a real cut
        if (e_ - s_ + 1) / fps < 0.25 and not any(abs(s_ - f_) <= 1 for f_ in flashes): items.append((s_, "very short shot (pop, effect or quick cut)", (e_ - s_ + 1) / fps))
    items.sort()
    if not items: rep.append("- none found")
    for k, (i, kind, v) in enumerate(items[:24]):
        t = i / fps; tt = [(i + o) / fps for o in (-2, -1, 0, 1, 2)]
        sheet([grab(V, x, 220) for x in tt], [f"{ts(x)}" for x in tt], 5, os.path.join(a.out, f"glitch_{k + 1:02d}.png"), f"{kind} @ {ts(t)}")
        rep.append(f"- {ts(t)} (frame {i}): {kind}, size {v:.3f}: `glitch_{k + 1:02d}.png`")
    if len(items) > 24: rep.append(f"- ... and {len(items) - 24} more")
    if flashes: rep.append(f"- flashes (sudden brightness, not counted as glitches): " + ", ".join(ts(i / fps) for i in flashes[:20]))
    if black: rep.append(f"- near-black frames: {len(black)} (first at {ts(black[0] / fps)}, last at {ts(black[-1] / fps)})")
    for i in freeze: rep.append(f"- frozen for 0.5 s+ from {ts(i / fps)}")

    for t in a.zoom:
        tt = [t + (k - 7) / fps for k in range(15)]
        sheet([grab(V, x, 200) for x in tt], [f"{ts(x)}" for x in tt], 5, os.path.join(a.out, f"zoom_{t:g}.png"), f"every frame around {ts(t)}")
        rep.append(f"- zoom: `zoom_{t:g}.png`")

    # --- sound: loudness over time, spikes, transcript
    if I["audio"]:
        r = subprocess.run(["ffmpeg", "-nostats", "-i", V, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
        mom = []
        for ln in r.splitlines():
            if "M:" in ln and " t:" in ln:
                try: mom.append((float(ln.split(" t:")[1].split()[0]), float(ln.split("M:")[1].split()[0])))
                except (ValueError, IndexError): pass
        summ = r[r.rfind("Summary:"):]
        get = lambda key: next((ln.split(":")[1].strip() for ln in summ.splitlines() if ln.strip().startswith(key)), "?")
        rep += ["", "## Sound", "", f"- overall loudness {get('I:')} (online videos aim for about -14 to -16 LUFS), true peak {get('Peak:')}"]
        if mom:
            m = np.array([x[1] for x in mom]); base = np.median(m[m > -70]) if (m > -70).any() else -30
            spikes, last = [], -9
            for t, v in mom:
                if v > base + 12 and v > -14 and t - last > 0.6: spikes.append((t, v)); last = t
            rep.append(f"- typical level {base:.0f} LUFS; loud moments (12 dB+ above it): " +
                       (", ".join(f"{ts(t)} ({v:.0f})" for t, v in spikes[:20]) or "none"))
            sil = [t for t, v in mom if v < -60]
            if len(sil) > 20: rep.append(f"- silent stretches: {len(sil) / 10:.1f} s in total")
        if not a.no_speech:
            try:
                from faster_whisper import WhisperModel
                y = subprocess.run(["ffmpeg", "-v", "error", "-i", V, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout
                segs, _ = WhisperModel("small.en", compute_type="int8").transcribe(np.frombuffer(y, np.float32), vad_filter=True,
                    vad_parameters=dict(threshold=0.12, min_silence_duration_ms=300), condition_on_previous_text=False)
                rep += ["", "## Speech (Whisper; may mishear names)", ""]
                lines = [f"- {ts(s.start)} to {ts(s.end)}: {s.text.strip()}" for s in segs]
                rep += lines or ["- no speech heard"]
            except Exception as e:  # noqa: BLE001
                rep += ["", f"(no transcript: {e})"]
    open(os.path.join(a.out, "report.md"), "w").write("\n".join(rep) + "\n")
    print("\n".join(rep)); print(f"\nfiles in {a.out}")


if __name__ == "__main__":
    main()
