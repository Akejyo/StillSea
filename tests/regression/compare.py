"""Compare all 10-bit samples before RGB conversion. Inputs are raw 4K P010 streams."""

import json
import subprocess as sp
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def compare(a, b, frames, out):
    w, h = 3840, 2160
    out.mkdir(parents=True, exist_ok=True)
    size = w * h * 3
    assert a.stat().st_size == b.stat().st_size == size * len(frames)
    opts = ["-f", "rawvideo", "-pixel_format", "p010le", "-video_size", "3840x2160", "-i"]
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-y"]
    graph = "[0:v]format=yuv420p10le[a];[1:v]format=yuv420p10le[b];[a][b]ssim=stats_file=ssim.txt"
    sp.run([*cmd, *opts, a, *opts, b, "-lavfi", graph, "-f", "null", "-"], cwd=out, check=True)
    stats = (out / "ssim.txt").read_text().splitlines()
    assert len(stats) == len(frames)
    sheet = Image.new("RGB", (1280, 216 * ((len(frames) + 1) // 2)), (14, 20, 27))
    ink = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=15)
    rows = []
    for i, n in enumerate(frames):
        sample = []
        images = []
        d = out / f"{n:06}"
        d.mkdir(exist_ok=True)
        for src, name in [(a, "reference"), (b, "result")]:
            raw = np.memmap(src, dtype="<u2", mode="r", offset=i * size, shape=size // 2)
            sample.append((raw >> 6).astype("i2"))
            image = d / (name + ".png")
            sp.run(
                [
                    *cmd,
                    "-skip_initial_bytes",
                    str(i * size),
                    *opts,
                    src,
                    "-vf",
                    "scale=in_range=tv:in_color_matrix=bt709:out_range=pc,format=rgb48le",
                    "-frames:v",
                    "1",
                    image,
                ],
                check=True,
            )
            with Image.open(image) as im:
                images.append(im.convert("RGB"))
        diff = np.abs(sample[0] - sample[1])
        mae = float(diff.mean())
        psnr = (
            "Infinity"
            if not diff.any()
            else float(10 * np.log10(1023**2 / np.mean(np.square(diff, dtype="d"))))
        )
        ssim = float(stats[i].split("All:")[1].split()[0])
        y = diff[: w * h].reshape(h, w)
        uv = diff[w * h :].reshape(h // 2, w // 2, 2).max(2).repeat(2, 0).repeat(2, 1)
        heat = np.maximum(y, uv).astype("i") * 32
        Image.fromarray(np.stack([heat, heat - 255, heat - 510], axis=2).clip(0, 255).astype("u1")).save(
            d / "heat.png"
        )
        pair = Image.new("RGB", (w * 2, h))
        for j, img in enumerate(images):
            pair.paste(img, (w * j, 0))
        pair.save(d / "pair.png", compress_level=1)
        x = 640 * (i % 2)
        top = 216 * (i // 2)
        sheet.paste(pair.resize((640, 180), Image.Resampling.LANCZOS), (x, top))
        ink.text(
            (x + 8, top + 7 + 180),
            f"REFERENCE    /    {n / 24:.3f} s     +     {n:06d}                     STILLSEA    /    SSIM {ssim:.6f}",
            font=font,
            fill="#c0d8df",
        )
        rows.append(dict(frame=n, time=n / 24, mae=mae, psnr=psnr, ssim=ssim, peak_error=int(diff.max())))
        print(n, mae, psnr, ssim, flush=True)
    sheet.save(out / "overview.png")
    (out / "metrics.json").write_text(json.dumps(rows, indent=2), encoding="utf8")
    assert min(r["ssim"] for r in rows) >= 0.999 and min(float(r["psnr"]) for r in rows) >= 50


if __name__ == "__main__":
    a, b, index, out = [Path(s).resolve() for s in sys.argv[1:]]
    compare(a, b, json.loads(index.read_text(encoding="utf8")), out)
