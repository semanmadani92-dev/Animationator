"""Thumbnails from a finished video: the best-looking frames, with big title text.

    ~/llvenv/bin/python thumb.py VIDEO OUTDIR --title "YUJI vs SCP-1471" [--sub "IT'S STILL IN THE PICTURE"] [--at 23.6] [--frames DIR]

Without --at, it scores ~80 frames (colour, contrast, sharpness, a face-sized bright spot) and saves
candidates.png (the top 8, numbered with their times). Pick one and rerun with --at T.
--frames DIR: take the frame from the render folder instead (no burnt-in captions), e.g. OUT/frames (30 fps, 0.7 s lead-in).
Writes thumb_916.png (1080x1920, Shorts) and thumb_169.png (1280x720, regular videos: blurred fill behind).
"""
import argparse, glob, os, subprocess
from io import BytesIO
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

FONT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
ap = argparse.ArgumentParser()
ap.add_argument("video"); ap.add_argument("out")
ap.add_argument("--title", default=""); ap.add_argument("--sub", default="")
ap.add_argument("--at", type=float); ap.add_argument("--frames")
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)

dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.video],
                           capture_output=True, text=True).stdout)


def grab(t, w=1080):
    if a.frames:                                   # the clean render frame (no captions) for video time t
        fs = sorted(glob.glob(os.path.join(a.frames, "*.png")))
        k = min(max(int(round((t - 0.7) * 30)), 0), len(fs) - 1)
        im = Image.open(fs[k]).convert("RGB")
        return im.resize((w, int(im.height * w / im.width)))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", a.video, "-frames:v", "1", "-vf", f"scale={w}:-2",
                          "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    return Image.open(BytesIO(raw)).convert("RGB")


def score(im):
    x = np.asarray(im.resize((180, 320)), np.float32) / 255
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    colour = np.sqrt((r - g).std() ** 2 + ((r + g) / 2 - b).std() ** 2)
    gray = x.mean(2); contrast = gray.std()
    sharp = np.abs(np.diff(gray, axis=0)).mean() + np.abs(np.diff(gray, axis=1)).mean()
    lum = gray.mean()
    blown = (gray > 0.92).mean()                    # flash frames and glowing screens are not good thumbnails
    return colour * 2 + contrast + sharp * 3 - abs(lum - 0.35) * 0.8 - blown * 4


if a.at is None:
    ts = np.linspace(1.0, dur - 1.0, 80)
    sc = sorted(((score(grab(t, 360)), t) for t in ts), reverse=True)
    pick, last = [], []
    for s, t in sc:                                # spread out: no two candidates within 1 s
        if all(abs(t - u) > 1.0 for u in last): pick.append(t); last.append(t)
        if len(pick) == 8: break
    ims = [grab(t, 270) for t in pick]
    S = Image.new("RGB", (270 * 4, ims[0].height * 2), (0, 0, 0)); d = ImageDraw.Draw(S); f = ImageFont.truetype(FONT, 22)
    for k, (im, t) in enumerate(zip(ims, pick)):
        S.paste(im, ((k % 4) * 270, (k // 4) * im.height))
        d.rectangle([(k % 4) * 270, (k // 4) * im.height, (k % 4) * 270 + 120, (k // 4) * im.height + 30], fill=(0, 0, 0))
        d.text(((k % 4) * 270 + 6, (k // 4) * im.height + 3), f"{k + 1}: {t:.1f}s", fill=(255, 230, 0), font=f)
    S.save(os.path.join(a.out, "candidates.png"))
    print("candidates.png:", ", ".join(f"{k + 1}={t:.1f}s" for k, t in enumerate(pick)), "-> rerun with --at T"); a.at = pick[0]


def text_block(img, lines, top_frac, sizes, colours):
    d = ImageDraw.Draw(img); W, H = img.size; y = int(H * top_frac)
    for txt, size, col in zip(lines, sizes, colours):
        if not txt: continue
        f = ImageFont.truetype(FONT, size)
        while d.textlength(txt, font=f) > W * 0.92 and size > 20: size -= 4; f = ImageFont.truetype(FONT, size)
        w = d.textlength(txt, font=f)
        d.text(((W - w) / 2, y), txt, font=f, fill=col, stroke_width=max(4, size // 9), stroke_fill=(0, 0, 0))
        y += int(size * 1.15)


base = ImageEnhance.Contrast(ImageEnhance.Color(grab(a.at)).enhance(1.25)).enhance(1.1)
v = base.resize((1080, 1920))
grad = Image.linear_gradient("L").resize((1080, 700)).transpose(Image.FLIP_TOP_BOTTOM)   # dark at the top, behind the title
v.paste(Image.new("RGB", (1080, 700), (0, 0, 0)), (0, 0), grad.point(lambda p: int(p * 0.65)))
text_block(v, [a.title, a.sub], 0.07, [130, 64], [(255, 255, 255), (255, 214, 0)])
v.save(os.path.join(a.out, "thumb_916.png"))

h = Image.new("RGB", (1280, 720))
bg = base.resize((1280, int(base.height * 1280 / base.width))).crop((0, 300, 1280, 1020)).filter(ImageFilter.GaussianBlur(28))
h.paste(ImageEnhance.Brightness(bg).enhance(0.5), (0, 0))
fg = base.resize((405, 720)); h.paste(fg, (800, 0))
words = a.title.split(" vs ") if " vs " in a.title else [a.title]
lines = [words[0] + " vs", words[1]] if len(words) == 2 else words
d = ImageDraw.Draw(h); y = 150
for k, txt in enumerate(lines + ([a.sub] if a.sub else [])):
    size = 64 if a.sub and k == len(lines) else 120
    f = ImageFont.truetype(FONT, size)
    while d.textlength(txt, font=f) > 740 and size > 20: size -= 4; f = ImageFont.truetype(FONT, size)
    d.text((50, y), txt, font=f, fill=(255, 214, 0) if size < 100 else (255, 255, 255), stroke_width=max(4, size // 9), stroke_fill=(0, 0, 0))
    y += int(size * 1.2)
h.save(os.path.join(a.out, "thumb_169.png"))
print(f"thumbnails from {a.at:.1f}s -> {a.out}/thumb_916.png, thumb_169.png")
