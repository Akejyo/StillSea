"""Materialize the two texture inputs required by the native renderer."""

from stillsea import runtime
import subprocess

import numpy as np
from PIL import Image

from stillsea.paths import key, read, sha, write

W, H = 4096, 2048


def procedural(name):
    rng = np.random.default_rng(481 if name == "moon" else 185)

    def field(n):
        x = rng.standard_normal((n, n * 2), dtype="f")
        return np.asarray(Image.fromarray(x).resize((W, H), Image.Resampling.BICUBIC))

    if name == "moon":
        height = sum(
            field(n) * a for n, a in [(16, 0.059), (48, 0.04), (128, 0.027), (512, 0.018), (2048, 0.012)]
        )
        for radius in rng.integers(4, 74, size=820):
            y, x = rng.integers(radius, [H - radius, W - radius])
            v, u = np.ogrid[-radius:radius, -radius:radius]
            d = np.hypot(v, u) / radius
            height[y - radius : y + radius, x - radius : x + radius] += 0.07 * np.exp(
                -180 * (d - 0.68) ** 2
            ) - 0.08 * np.maximum(0, 1 - (d / 0.67) ** 2)
        y, x = np.gradient(height)
        out = np.ones((H, W, 4), np.uint8) * 255
        for i, a in enumerate([0.36 + height, 0.5 + 2 * x, 0.5 + 2 * y]):
            a = a.clip(0, 1)
            out[:, :, i] = np.rint(
                255 * np.where(a <= 0.0031308, 12.92 * a, 1.055 * a ** (1 / 2.4) - 0.055)
            )
    else:
        y, x = np.ogrid[-1 : 1 : complex(H), -1 : 1 : complex(W)]
        light = (0.018 * np.exp(-(((y + 0.08 * np.sin(np.pi * x)) / 0.22) ** 2))).astype("f")
        light *= np.maximum(0, 1 + 0.25 * field(24) + 0.18 * field(128))
        light.flat[rng.integers(W * H, size=39000)] = rng.lognormal(-1.1, 0.95, 39000)
        out = np.ones((H, W, 4), "<f2")
        for i, k in enumerate([0.87, 0.93, 1.0]):
            out[:, :, i] = light * k
    return out.tobytes()


def convert(name, path):
    fmt = "rgba" if name == "moon" else "gbrpf16le"
    size = subprocess.check_output(
        [
            runtime.tool("ffprobe"),
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height",
            "-of",
            "csv=p=0",
            path,
        ]
    ).strip()
    if size != b"4096,2048":
        raise ValueError("Expected 4096x2048 texture")
    raw = subprocess.check_output(
        [runtime.tool("ffmpeg"), "-v", "error", "-nostdin", "-i", path, "-pix_fmt", fmt, "-f", "rawvideo", "-"]
    )
    if name == "stars":
        a = np.frombuffer(raw, "<f2").reshape(3, -1)
        raw = np.column_stack((a[2], a[0], a[1], np.ones_like(a[0]))).astype("<f2").tobytes()
    return raw


def textures(paths, sources, base):
    paths.tex.mkdir(exist_ok=True)
    result = {}
    for name, size in [("moon", 4), ("stars", 8)]:
        dest = paths.tex / (name + ".bin")
        meta = dest.with_suffix(".json")
        path = (base / sources[name]).resolve() if sources.get(name) else None
        source = sha(path) if path else "procedural"
        version = key(
            source,
            sha(__file__),
            np.__version__,
            subprocess.check_output([runtime.tool("ffmpeg"), "-version"]).decode().splitlines()[0],
        )
        old = read(meta) if meta.exists() else {}
        if old.get("version") != version or not dest.exists() or sha(dest) != old["sha256"]:
            data = convert(name, path) if path else procedural(name)
            if len(data) != W * H * size:
                raise ValueError("Texture payload size")
            tmp = dest.with_suffix(".part")
            tmp.write_bytes(data)
            tmp.replace(dest)
            write(meta, dict(source=source, version=version, sha256=sha(dest)))
        result[name] = read(meta)["sha256"]
    return result
