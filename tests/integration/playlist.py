"""Offline synthetic v2 playlist, cache and memory checks."""

import subprocess as sp
import tempfile
import time
import wave
from pathlib import Path

import numpy as np
import psutil
from PIL import Image

from stillsea.audio.playlist import playlist
from stillsea.export.pipeline import setup
from stillsea.paths import Paths, sha, write
from stillsea.progress import exclusive
from stillsea.project import load
from stillsea.timeline.timeline import Timeline


def test(p):
    base = p.input / "cases"
    base.mkdir(exist_ok=True)
    config = base / "work.json"

    def source(n, seconds, rate=44100):
        path = base / f"音 {n}.wav"
        t = np.arange(round(seconds * rate)) / rate
        with wave.open(str(path), "wb") as f:
            f.setparams((1, 2, rate, 0, "NONE", ""))
            f.writeframes((np.sin(400 * t) * 5000).astype("<i2").tobytes())
        return path.name

    def normalized(**opts):
        write(config, dict(version=2, **opts))
        return load(config)

    def prepare(**opts):
        spec = normalized(**opts)
        spec["_padding"] = 0
        return playlist(spec, base, p.cache)

    def bad(path, **opts):
        try:
            prepare(**opts)
        except ValueError as e:
            assert path in str(e), (path, str(e))
            return
        raise AssertionError(opts)

    bad("empty", directory=".")
    bad("empty", tracks=[])
    f = source(10, 0.125)
    g = source(2, 1.103, 48000)
    h = source(1, 0.025)
    assert [Path(i["file"]).name for i in normalized(directory=".")["tracks"]] == [h, g, f]
    bad("tracks[1].id", tracks=[dict(file=f, id="K")] * 2)
    bad("tracks[0].file", tracks=[dict(file="notfound.wav")])
    bad("tracks[0].fade", tracks=[dict(file=f, fade_out=12)])
    bad("gap", tracks=[dict(file=f)], gap=-1)
    bad("unknown", tracks=[dict(file=f, gaip=2)])
    tracks = [dict(file=f, gap=0, id="../x"), dict(file=g, gap=0.3), dict(file=h)]
    info = prepare(tracks=tracks, fade_out=4)
    assert info["rows"][0]["id"] == "01" and info["rows"][2]["gap_samples"] == 0
    assert info["rows"][0]["title"] == Path(f).stem and info["rows"][0]["artist"] == ""
    assert info["rows"][2]["start_sample"] == sum(r["samples"] for r in info["rows"][:2]) + 14400
    assert prepare(tracks=tracks[::-1])["rows"][0]["instance"] != "../x"
    q = Timeline(info, p.cache)
    windows = list(q.world.join_windows.values())
    assert 0 <= windows[0][0] < windows[0][1] <= windows[1][0] < windows[1][1] <= q.total
    assert q.frame(0.125) == q.frame(0.125)
    r = info["rows"][0]
    a = p.cache / r["analysis"]
    stamp = lambda: (a.stat().st_mtime_ns, sha(a))
    before = stamp()
    other = prepare(tracks=[dict(file=f, title="A", style="dawn")])
    same = prepare(tracks=[dict(file=f, title="B", cover="missing.jpg")])
    assert other["mix"] == same["mix"] and before == stamp()
    assert prepare(tracks=[dict(file=f, gain_db=-3)])["mix"] != other["mix"]
    for path in [a, Path(r["raw"]), p.cache / other["mix"]]:
        digest = sha(path)
        path.write_bytes(b"damaged")
        prepare(tracks=[dict(file=f)])
        assert sha(path) == digest
    source(10, 0.25)
    assert prepare(tracks=[dict(file=f)])["rows"][0]["analysis"] != r["analysis"]
    with exclusive(p):
        try:
            with exclusive(p):
                raise AssertionError("Concurrent writer")
        except RuntimeError:
            pass
    art = base / "front.jpg"
    exif = Image.Exif()
    exif[274] = 6
    Image.new("RGB", (150, 100), "navy").save(art, exif=exif)
    tagged = base / "embedded.mp3"
    sp.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            base / g,
            "-i",
            art,
            "-map",
            "0:a",
            "-map",
            "1",
            "-c:v",
            "copy",
            "-metadata",
            "title=Tag test",
            "-metadata",
            "artist=Performer",
            "-metadata",
            "album=Blue",
            "-disposition:v",
            "attached_pic",
            tagged,
        ],
        check=True,
    )
    pic = prepare(tracks=[dict(file=tagged.name)], typography=True)["rows"][0]
    assert (pic["title"], pic["artist"], pic["album"]) == ("Tag test", "Performer", "Blue")
    assert Image.open(pic["cover"]).size == (100, 100)
    aac = base / "padding.m4a"
    sp.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-stream_loop",
            "-1",
            "-i",
            base / g,
            "-ar",
            "44100",
            "-t",
            "3",
            "-c:a",
            "aac",
            aac,
        ],
        check=True,
    )
    raw = prepare(tracks=[dict(file=aac.name)])["rows"][0]
    adjusted = prepare(tracks=[dict(file=aac.name)], m4a_timing="packet")["rows"][0]
    print("M4A samples", raw["samples"], adjusted["samples"])
    if adjusted["packet_end"] is not None:
        assert adjusted["samples"] == 144000 <= raw["samples"]
    metrics = {}
    for n in [1, 3, 8, 9, 20, 50]:
        rows = [dict(file=g, title="雨 海浪 Ocean " + str(i), style="deep-night") for i in range(n)]
        rows[-1].update(cover="front.jpg", title="海の音 Endless " * 35, artist="Blue " * 80)
        normalized(tracks=rows, typography=True, title="水と空", artist="Art", gap=0, playlist_page=n != 1)
        start = time.monotonic()
        s, pack = setup(p, config, 1920)
        assert s.start == 19 + 21 * ((n + 7) // 8 if n != 1 else 0)
        assert len(set(id(x) for x in s.q.songs)) == 1
        assert s.q.world.evaluate(0) == s.q.world.evaluate(s.q.total)
        for frame in range(0, s.count, 7):
            assert len(s.packet(frame)) == 448 and len(s.art(frame / 24)[3]) <= 9
        assert not (pack.parent.parent / "x").exists()
        metrics[str(n)] = dict(
            seconds=time.monotonic() - start,
            rss_MiB=psutil.Process().memory_info().rss / 2**20,
            bytes=pack.stat().st_size,
            plates=len(s.plates),
            pages=s.cfg["pages"],
        )
        print(n, metrics[str(n)], flush=True)
    write(p.root.parent / "stress.json", metrics)


if __name__ == "__main__":
    parent = Paths().root / "checks"
    parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=parent) as folder:
        test(Paths(folder))
    print("PASS v2 playlist")
