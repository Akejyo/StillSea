"""Create the example in the selected workspace. No network or media library."""

import argparse
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from stillsea.paths import Paths, read, write


def generate(folder):
    folder.mkdir(parents=True, exist_ok=True)
    spec = read(Path(__file__).with_name("project.json"))
    row = spec["tracks"][0]
    rate = 48000
    t = np.arange(rate * 30) / rate
    tau = np.pi * 2
    pad = np.zeros_like(t)
    for i, f in enumerate([146.83, 220, 277.18, 329.63, 440]):
        pad += 0.055 * (1 + 0.48 * np.cos(0.51 * t + i)) * np.sin(tau * f * t + 0.37 * np.sin(0.78 * t + i))
    pulse = t % 1.5
    pad += 0.23 * np.sin(tau * 55 * t) * np.exp(-3 * pulse) * np.minimum(pulse * 45, 1)
    for i, at in enumerate([3, 6.75, 9, 13.5, 15, 18, 18.75, 22.5, 25.5]):
        x = np.maximum(t - at, 0)
        pad += (
            0.065 * np.sin(tau * [1320, 1760, 2217.46][i % 3] * x) * np.exp(-5 * x) * np.minimum(120 * x, 1)
        )
    pad *= np.sin(np.pi / 2 * np.minimum(1, np.minimum(t, 30 - t) / 2.5)) ** 2
    stereo = np.column_stack((pad, 0.83 * pad + 0.17 * np.roll(pad, 280)))
    with wave.open(str(folder / row["file"]), "wb") as f:
        f.setparams((2, 2, rate, 0, "NONE", ""))
        f.writeframes(np.rint(stereo * 32767).astype("<i2").tobytes())
    cover = Image.new("RGB", (720, 720), "#112037")
    ink = ImageDraw.Draw(cover)
    ink.ellipse((228, 180, 492, 444), fill="#a8d6cd")
    for y in range(365, 600, 16):
        ink.line((86, y, 634, y), fill="#467e91", width=6)
    cover.save(folder / row["cover"])
    write(folder / "project.json", spec)
    print(folder / "project.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=Path)
    generate(Paths(parser.parse_args().workspace).input / "minimal")
