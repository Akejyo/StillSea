"""Summarize actual mixed PCM in bounded blocks and reuse 100 Hz analysis."""

import math
import wave
from pathlib import Path
import numpy as np
from ..audio.playlist import probe
from ..audio.envelope import music_envelope


def db(power):
    return round(10 * math.log10(power), 2) if power > 0 else None


def measure(w, row, data):
    n = row["samples"]
    w.setpos(row["start_sample"])
    energy = []
    peak = 0
    for i in range(0, n, 24000):
        x = np.frombuffer(w.readframes(min(24000, n - i)), "<i2").astype(float) / 32768
        peak = max(peak, float(abs(x).max()))
        energy.append(float(x @ x) / 2)
    counts = np.minimum(24000, n - np.arange(len(energy)) * 24000)
    power = np.array(energy) / counts

    def window(i):
        return [i * 0.5, min(n / 48000, (i + 1) * 0.5), db(power[i])]

    status = "不足两秒" if n < 96000 else "未见明显起伏"
    points = {}
    if not peak:
        status = "混音静音"
    elif n >= 96000 and power.min() < power.max() * 0.4:
        status = "曲内有起伏"
        points = dict(quiet=window(int(power.argmin())), strong=window(int(power.argmax())))
    f = data["features"]
    env = np.ones(len(f)) * music_envelope(np.arange(len(f)) * 480, n, row["fade_in"], row["fade_out"])
    bands = np.sum((f[:, 1:5] * env[:, None]) ** 2, axis=0)
    events = np.rint(data["onsets"] * 100).astype(int)
    flux = f[:, 5] * env
    top = (
        sorted((int(i) for i in events if flux[i] > 0.001 and i * 480 < n), key=lambda i: -flux[i])
        if peak
        else []
    )
    return dict(
        status=status,
        rms_dbfs=db(sum(energy) / n),
        peak_dbfs=db(peak**2),
        thirds_dbfs=[
            db(float(sum(np.array(energy)[g]) / sum(counts[g])))
            for g in np.array_split(np.arange(len(power)), min(3, len(power)))
        ],
        relative_windows=points,
        candidate=(
            points["strong"][0] + 0.25
            if points and points["strong"][1] - points["strong"][0] >= 0.25
            else row["seconds"] / 2
        ),
        mono_band_share=[round(float(x / bands.sum()), 4) for x in bands]
        if peak and bands.sum() > 0
        else None,
        flux_peaks=len(top),
        top_seconds=[i / 100 for i in top[:4]],
    )


def collect(s, spec):
    result = []
    cache = {}
    with wave.open(str(s.audio)) as w:
        for r, o, data in zip(s.q.rows, spec["tracks"], s.q.songs):
            p = Path(r["source"])
            if p not in cache:
                cache[p] = probe(p)[1]
            labels = {
                k: "project"
                if k in o
                else "tag"
                if cache[p].get(k)
                else "filename"
                if k == "title"
                else "empty"
                for k in ("title", "artist", "album")
            }
            result.append(
                dict(
                    id=r["instance"],
                    number=r["id"],
                    title=r["title"],
                    labels=labels,
                    film=[s.start + r["start"], s.start + r["end"]],
                    playlist=[r["start"], r["end"]],
                    seconds=r["seconds"],
                    gap=r["gap_samples"] / 48000,
                    gain_db=r["gain_db"],
                    fades=[r["fade_in"], r["fade_out"]],
                    **measure(w, r, data),
                )
            )
    return dict(trim_db=spec["trim_db"], rows=result)


def prose(metrics):
    lines = [
        "混音响度用整曲 RMS dBFS 表示。相对强弱在曲内比较。频带占比依次为次低、低、中、高，瞬态仅供定位。"
    ]
    for a in metrics["rows"]:

        def fmt(v):
            return "静音" if v is None else str(v)

        lines.append(
            f"{a['number']}  {a['title']}  ·  {a['id']}  ·  成片 {a['film'][0]:.3f}–{a['film'][1]:.3f} 秒\n"
            f"{a['status']}，RMS {fmt(a['rms_dbfs'])} dBFS，分段 {' / '.join(map(fmt, a['thirds_dbfs']))}，"
            f"频带 {a['mono_band_share'] or '无有效信号'}，瞬态候选 {a['flux_peaks']}，建议查看曲内 {a['candidate']:.2f} 秒。"
        )
    return "\n\n".join(lines)
