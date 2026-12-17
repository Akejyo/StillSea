import os
import wave

import numpy as np

from .envelope import RATE, music_envelope


def voice(r):
    return np.memmap(r["raw"], "<f4", "r").reshape(-1, 2) if r.get("raw") else None


def blocks(r, settings, begin=0, stop=None):
    src = voice(r)
    count = r["samples"]
    gap = r["gap_samples"]
    total = count + gap if stop is None else min(stop, count + gap)
    for pos in range(begin, total, RATE * 2):
        num = min(total - pos, RATE * 2)
        mix = np.zeros((num, 2), dtype="d")
        m = max(0, min(count - pos, num))
        if m and src is not None:
            mix[:m] = src[pos : pos + m]
            if r["fade_in"] or r["fade_out"]:
                g = music_envelope(pos + np.arange(m), count, r["fade_in"], r["fade_out"])
                mix[:m] *= g[:, None]
        mix *= 32768 * 10 ** ((settings["trim_db"] + r.get("gain_db", 0)) / 20)
        if not np.isfinite(mix).all() or mix.min() <= -32767.5 or mix.max() >= 32766.5:
            raise ValueError(
                "Peak at " + r.get("instance", r["id"]) + " / " + str(pos / RATE) + " s. Reduce trim_db."
            )
        yield np.rint(mix).astype("<i2").tobytes()


def build_mix(dest, rows, settings):
    tmp = dest.with_suffix(".%d.tmp" % os.getpid())
    with wave.open(str(tmp), "wb") as out:
        out.setparams((2, 2, RATE, 0, "NONE", ""))
        for r in rows:
            for data in blocks(r, settings):
                out.writeframesraw(data)
    tmp.replace(dest)
