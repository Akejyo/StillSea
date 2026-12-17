"""Run on Windows after building. All artifacts stay in the chosen workspace."""

import argparse
import subprocess as sp
import sys
from pathlib import Path

import numpy as np

from stillsea.export.pipeline import setup
from stillsea.export.verify import verify
from stillsea.paths import ROOT, Paths, read, sha, write


def run(paths):
    base = paths.input / "minimal"
    sp.run([sys.executable, ROOT / "examples/minimal/generate.py", "--workspace", paths.root], check=True)
    spec = read(base / "project.json")
    result = {}
    for ext, codec in [
        ("wav", "pcm_s16le"),
        ("flac", "flac"),
        ("mp3", "libmp3lame"),
        ("m4a", "aac"),
        ("ogg", "libvorbis"),
    ]:
        f = base / ("测试 波の音." + ext)
        sp.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-i",
                base / "Tides.wav",
                "-t",
                "3",
                "-ar",
                "44100",
                "-ac",
                "1",
                "-c:a",
                codec,
                f,
            ],
            check=True,
        )
        spec["tracks"][0]["file"] = f.name
        write(base / "format.json", spec)
        s, _ = setup(paths, base / "format.json", 1920)
        assert abs(s.samples / 48000 - 3) < 0.1
        assert np.std(s.q.songs[0]["curves"][:, 0]) > 0.001
        assert set(s.q.EvaluateMusicState(1)["ahead"]) == {50, 250, 1000, 3000, 10000}
        result[ext] = s.samples
    spec = read(base / "project.json")
    spec["typography"] = True
    spec["artist"] = "Test Artist"
    spec["tracks"][0]["album"] = "海の音"
    spec["tracks"][0]["title"] = "海浪"
    write(base / "layout.json", spec)
    s, _ = setup(paths, base / "layout.json", 1920)
    assert s.count == 2400 and s.art(24)[3] == [1.0, 1.0] and s.art(40)[3] == [1.0, 1.0, 1.0]
    assert s.plates["Credits"]["items"][0]["text"] == "Visuals by Test Artist"
    assert s.packet(959) == s.packet(959) and len(s.packet(960)) == 448
    assert s.packet(960)[48:64] == bytes(16)
    spec = read(base / "project.json")
    spec["tracks"][0].update(id="01", fade_out=1.0)
    spec["tracks"].append(dict(spec["tracks"][0], id="02", fade_in=1.0))
    write(base / "join.json", spec)
    s, _ = setup(paths, base / "join.json", 1920)
    assert s.q.interlude(32) and s.q.music_gain(32) == 0 and s.count == 64 * 24
    assert s.q.rows[1]["start"] == 34
    dest = paths.output / "拼接 test.mp4"
    opt = [
        "--project",
        base / "join.json",
        "--profile",
        "preview",
        "--workspace",
        paths.root,
        "--start",
        "28",
        "--duration",
        "8",
        "--segment-seconds",
        "2",
        "--output",
        dest,
    ]

    def call(cmd, *extra):
        log = sp.check_output([sys.executable, "-X", "utf8", "-m", "stillsea", cmd, *opt, *extra]).decode(
            "utf8"
        )
        print(log, flush=True)
        return log

    assert "Checkpoint saved" in call("render", "--stop-after", "1")
    first = max(
        (paths.cache / "segments").glob("*/compat-000000672-48.mp4"), key=lambda f: f.stat().st_mtime_ns
    )

    def stamp():
        return first.stat().st_mtime_ns, sha(first)

    before = stamp()
    log = call("resume")
    assert "Reusing compat-000000672" in log and stamp() == before
    v = verify(dest, paths.cache / "Master.wav", 672, 192, 1920, "compat")
    assert v["chapters"] == 2
    parts = sorted(first.parent.glob("*.frames"))
    assert b"".join(p.read_bytes() for p in parts if 672 <= int(p.stem.split("-")[1]) < 864) == b"".join(
        s.packet(n) for n in range(672, 864)
    )
    result["join"] = v
    write(paths.logs / "integration.json", result)
    print(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=Path)
    run(Paths(parser.parse_args().workspace))
