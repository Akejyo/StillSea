from stillsea import runtime
import subprocess

import numpy as np

from . import music

BANDS = ["rms", "sub", "bass", "mid", "high", "flux", "short", "long"]
FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def features(wav):
    # Flushed PCM is streamed through the decoder. The largest live array is one 24 kHz mono song.
    pcm = subprocess.check_output(
        [
            runtime.tool("ffmpeg"),
            "-v",
            "error",
            "-nostdin",
            "-i",
            str(wav),
            "-ar",
            "24000",
            "-ac",
            "1",
            "-f",
            "s16le",
            "-",
        ],
        creationflags=FLAGS,
    )
    x = np.frombuffer(pcm, "<i2").astype("f") / 32768
    del pcm
    curves, (waves, stars) = music.analyze(x)
    count = len(curves)
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, 512), 1024)[::240][:count]
    feats = np.empty((count, len(BANDS)), dtype="f")
    win = np.hanning(1024).astype("f")
    last = np.zeros(513)
    for i in range(0, count, 512):
        batch = frames[i : i + 512]
        spec = np.abs(np.fft.rfft(batch * win, axis=1)) / 512
        power = spec * spec
        data = feats[i : i + 512]
        data[:, 0] = np.sqrt((batch * batch).mean(1))
        for k, (a, b) in enumerate(((1, 3), (3, 11), (11, 171), (171, 513)), 1):
            data[:, k] = np.sqrt(power[:, a:b].sum(1))
        data[:, 5] = np.maximum(0, np.diff(spec, axis=0, prepend=last[None, :])).sum(1)
        last = spec[-1]
    for j, r in [(6, 12), (7, 500)]:
        s = np.cumsum(np.pad(feats[:, 0], (r + 1, r), mode="edge"), dtype="d")
        feats[:, j] = (s[2 * r + 1 :] - s[: -2 * r - 1]) / (2 * r + 1)
    f = feats[:, 5]
    onsets = np.flatnonzero((f > np.quantile(f, 0.95)) & (f >= np.roll(f, 1)) & (f > np.roll(f, -1)))
    return dict(
        curves=curves,
        waves=np.asarray(waves).reshape(-1, 3),
        stars=np.asarray(stars).reshape(-1, 3),
        features=feats,
        onsets=onsets / 100.0,
    )
