import numpy as np

SR = 24000


def analyze(x):
    if not len(x):
        raise ValueError("Empty audio")
    n = (len(x) + 239) // 240
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, 512), 1024)[::240][:n]
    win = np.hanning(1025)[:-1]
    freq = np.arange(512) * SR / 1024
    energy, bass, lo, hi, bed, tone, treble = np.zeros((7, n))
    bins = np.arange(512)
    l = (bins - 6).clip(0)
    r = (bins + 7).clip(max=512)
    for a in range(0, n, 384):
        b = min(a + 384, n)
        rows = frames[np.arange(a - 11, b + 10).clip(0, n - 1)]
        p = (np.abs(np.fft.rfft(rows * win, axis=1)[:, :512]) ** 2).astype("f")
        median = np.median(np.lib.stride_tricks.sliding_window_view(p[1:], 21, axis=0), axis=-1)
        flux = np.maximum(0, np.diff(np.sqrt(p[10:-10]), axis=0))
        p = p[11:-10]
        sums = np.pad(p.cumsum(axis=1, dtype="d"), ((0, 0), (1, 0)))
        h = median / (median + (sums[:, r] - sums[:, l]) / (r - l) + 1e-12)
        energy[a:b] = np.sqrt(sums[:, -1])
        bass[a:b] = np.sqrt(sums[:, 8] - sums[:, 1])
        lo[a:b] = (flux[:, 1:8] * (1 - 0.67 * h[:, 1:8])).sum(1)
        hi[a:b] = (flux[:, 41:] * (1 - h[:, 41:])).sum(1)
        treble[a:b] = np.sqrt(sums[:, -1] - sums[:, 41])
        harm = p * h * h * ((freq > 100) & (freq < 5000))
        bed[a:b] = np.sqrt(harm.sum(1))
        tone[a:b] = (harm * np.log2(np.maximum(1, freq / 100))).sum(1) / (harm.sum(1) + 1e-8)
    ref = np.quantile(energy, 0.99) or energy.max() or 1
    groups = []
    for k, arr in enumerate((lo, hi)):
        peak = max(np.quantile(arr, 0.99), 0.09 * arr.max(), ref * 0.003)
        avg, last = 0, -100
        events = []
        for i, v in enumerate(arr):
            threshold = max(peak * (0.17 if k else 0.21), 2.1 * avg)
            avg += 0.035 * (v - avg)
            if v < threshold or energy[i] < ref * 0.012 or i - last < (17 if k else 27):
                continue
            # Reject spectral leakage from an otherwise isolated bass attack.
            if k and treble[i] < 0.01 * ref:
                continue
            if not k and (
                i == 0
                or i >= n - 2
                or bass[i] < max(0.21 * energy[i], 0.041 * ref)
                or max(bass[i : i + 3]) - min(bass[max(0, i - 5)], bass[max(0, i - 3)]) < 0.095 * ref
            ):
                continue
            if v < arr[max(0, i - 5) : i + 7].max():
                continue
            events.append((i / 100, min(1.0, 0.25 + 0.72 * v / peak), i + 53 * (1 - k)))
            last = i
        if k:
            # Keep only salient treble attacks with enough empty sky between them.
            picks = []
            for i, event in enumerate(events):
                if event[1] < 0.68 or (picks and event[0] - picks[-1][0] < 8.5):
                    continue
                if any(q[0] - event[0] < 0.85 and q[1] > event[1] + 0.09 for q in events[i + 1 : i + 6]):
                    continue
                picks.append(event)
            events = picks
        groups.append(events)

    # All curves are evaluated in song time. Seeking, pausing and replaying
    # therefore produce the same surface without any accumulated simulation.
    def unit(y, minimum):
        return np.clip(y / max(np.quantile(y, 0.97), minimum, 1e-9), 0.0, 1.0)

    def blur(y, radius):
        # Two centered box filters form a triangular window; no time lag.
        for _ in range(2):
            acc = np.cumsum(np.pad(y, (radius + 1, radius), mode="edge"), dtype="d")
            y = (acc[2 * radius + 1 :] - acc[: -2 * radius - 1]) / (2 * radius + 1)
        return y

    normalized_bed = unit(bed, 0.07 * ref)
    harmonic = blur(normalized_bed, 130)
    color = blur(np.clip(tone / 5.0, 0, 1) * normalized_bed, 155)
    melody = 0.19 + 0.77 * harmonic
    timbre = np.clip(0.5 + color - 0.42 * blur(normalized_bed, 155), 0.12, 0.88)
    galaxy = blur(unit(energy, 0.12 * ref), 860) - 0.45
    low = blur(unit(bass, 0.12 * ref), 24)
    # One broad crest per phrase. Merging nearby hits avoids a stack of
    # parallel stripes. A 5.4 s lifetime and 2.8 s spacing need just two slots.
    swells = []
    for when, amp, seed in groups[0]:
        if swells and when - swells[-1][0] < 2.8:
            start, level, key = swells[-1]
            if when - start < 0.40:
                swells[-1] = (start, max(level, amp), key)
            continue
        i = round(when * 100)
        level = 0.76 * amp + 0.24 * low[i]
        swells.append((when, level, seed))
    curves = np.column_stack((melody, timbre, galaxy)).astype("<f")
    return curves, (swells, groups[1])
