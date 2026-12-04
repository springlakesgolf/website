#!/usr/bin/env python3
"""Re-encode the two home page motion clips from the Higgsfield/Seedance renders (Cullen, 2026-12-03).

Run by hand: python3 tools/motion_encode.py   (needs ffmpeg, Pillow, numpy)
Writes tools/motion/*.mp4 and assets/video/*.mp4. No boomerang: each clip plays forward once and the page holds the
last frame. Changes from the 2026-11-30 encode, from the design review:
  * the camera eases to a stop over the last ~0.7 s (time remap, blended in-between frames; motion-compensated interpolation smeared the trees) instead of freezing at speed
  * colour is fitted per channel (mean and spread) to the first frame of the poster photo, so the photo to clip hand-off
    does not pop, and the sharpening is lighter (less crunch on the pines)
"""
import subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
M = Path.home()/"Downloads/Marketing & Promotions"
CLIPS = {
    # name: (source render, poster photo, width x height, source seconds kept, ease-out seconds, end speed)
    "hero-aerial": (M/"Higgsfield test clip 2 tighter prompt 2026-11-30.mp4", ROOT/"assets/img/hero-aerial.jpg", (1920, 1080), 5.04, 0.7, 0.55),
    "island-green": (M/"Course motion clips 2026-11-30/Spring Lakes island green aerial Seedance 2026-11-30.mp4",
                     ROOT/"assets/img/sl26-island-green-m.webp", (1440, 1080), 2.6, 0.7, 0.55),
}

def stats(img, w=320):
    a = np.asarray(img.convert("RGB").resize((w, int(w*img.size[1]/img.size[0])))).astype(float).reshape(-1, 3)
    return a.mean(0), a.std(0)

def fit(src_png, poster):
    (sm, ss), (pm, ps) = stats(Image.open(src_png)), stats(Image.open(poster))
    gain = ps/ss
    off = pm - sm*gain
    return gain, off

def ease_expr(keep, ease, end):
    """setpts expression: real time until keep-ease, then speed falls linearly from 1 to `end` (camera settles)."""
    a, L, k = keep-ease, ease, 1-end
    return f"(if(lte(T,{a}),T,{a}-({L}/{k})*log(1-{k}*(T-{a})/{L})))/TB"

def run(name, gain, off):
    src, poster, (w, h), keep, ease, end = CLIPS[name]
    lut = ":".join(f"{c}='clip(val*{g:.4f}+{o:.3f},0,255)'" for c, g, o in zip("rgb", gain, off))
    vf = (f"trim=duration={keep},setpts=PTS-STARTPTS,setpts='{ease_expr(keep, ease, end)}',"
          f"minterpolate=fps=48:mi_mode=blend,scale={w}:{h}:flags=lanczos,unsharp=5:5:0.3,lutrgb={lut},"
          "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p")
    out = ROOT/"tools/motion"/f"{name}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-an", "-vf", vf, "-c:v", "libx264", "-preset", "slow", "-crf", "22",
                    "-colorspace", "bt709", "-color_range", "tv", "-movflags", "+faststart", str(out)], check=True)
    return out

def first_frame(path, td, name):
    f0 = Path(td)/name
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-frames:v", "1", str(f0)], check=True)
    return f0

def encode(name):
    src, poster = CLIPS[name][0], CLIPS[name][1]
    with tempfile.TemporaryDirectory() as td:
        gain, off = fit(first_frame(src, td, "src.png"), poster)
        pm = stats(Image.open(poster))[0]
        for _ in range(2):  # closed loop: the encode/decode round trip shifts the mean a couple of levels, so correct it once
            out = run(name, gain, off)
            em = stats(Image.open(first_frame(out, td, "enc.png")))[0]
            if np.abs(pm - em).max() < 0.7: break
            off = off + (pm - em)
    (ROOT/"assets/video").mkdir(parents=True, exist_ok=True)
    (ROOT/"assets/video"/out.name).write_bytes(out.read_bytes())
    print(name, "gain", gain.round(3), "offset", off.round(1), "first-frame mean error", (em - pm).round(1), out.stat().st_size // 1024, "KB")

if __name__ == "__main__":
    for n in (sys.argv[1:] or CLIPS):
        encode(n)
