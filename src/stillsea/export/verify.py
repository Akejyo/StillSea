"""Decode a short export and check exact presentation cadence and PCM alignment."""

from stillsea import runtime
import json
import subprocess as sp
import wave
from pathlib import Path

import numpy as np

from .encode import FPS, probe, verify_video


def verify(path, master, start, count, width, profile):
    metadata = probe(path)
    v, a = metadata["streams"][:2]
    verify_video(v, width, profile, count)
    assert (
        v["color_range"] == "tv"
        and a["codec_name"] == "aac"
        and int(a["sample_rate"]) == 48000
        and a["channels"] == 2
    )
    assert (
        abs(float(v["duration"]) - count / FPS) < 0.002 and abs(float(a["duration"]) - count / FPS) < 0.002
    )
    assert all(abs(float(s["start_time"])) < 0.001 for s in (a, v))
    with Path(path).open("rb") as f:
        header = f.read(2**20)
        assert 0 < header.find(b"moov") < header.find(b"mdat")

    def inspect(stream, what, field):
        return json.loads(
            sp.check_output(
                [
                    runtime.tool("ffprobe"),
                    "-v",
                    "error",
                    "-select_streams",
                    stream,
                    "-show_entries",
                    what + "=" + field,
                    "-of",
                    "json",
                    path,
                ]
            )
        )[what + "s"]

    dts = [int(p["dts"]) for p in inspect("v:0", "packet", "dts")]
    assert len(dts) == count and set(np.diff(dts)) == ({1000} if count > 1 else set())
    pts = [int(f["best_effort_timestamp"]) for f in inspect("v:0", "frame", "best_effort_timestamp")]
    assert pts == list(range(0, count * 1000, 1000))
    audio = inspect("a:0", "packet", "pts,duration")
    assert all(int(p["pts"]) + int(p["duration"]) == int(q["pts"]) for p, q in zip(audio, audio[1:]))
    buf = sp.check_output(
        [runtime.tool("ffmpeg"), "-v", "error", "-xerror", "-i", path, "-map", "0:a:0", "-f", "f32le", "-"]
    )
    decoded = np.frombuffer(buf, "<f4").reshape(-1, 2)
    samples = count * 2000
    assert samples <= len(decoded) < samples + 1024
    with wave.open(str(master)) as f:
        f.setpos(start * 2000)
        ref = np.frombuffer(f.readframes(samples), "<i2").reshape(-1, 2) / 32768.0
    delays = []
    for index in range(0, samples - 24000, 48000):
        x = ref[index : index + 24000, 0]
        y = decoded[index : index + 24000, 0]
        if np.std(x) < 0.003:
            continue
        corr = np.fft.irfft(np.fft.rfft(y, 65536) * np.conj(np.fft.rfft(x, 65536)), 65536)
        lag = int(corr.argmax())
        if lag > 32768:
            lag -= 65536
        delays.append(lag)
    if delays:
        assert max(map(abs, delays)) <= 2, delays
    return dict(
        frames=count,
        seconds=count / FPS,
        codec=v["profile"],
        pix_fmt=v["pix_fmt"],
        color=v["color_space"],
        audio_seconds=float(a["duration"]),
        chapters=len(metadata["chapters"]),
        lags=delays,
        bytes=path.stat().st_size,
        cadence="exact",
        faststart=True,
    )
