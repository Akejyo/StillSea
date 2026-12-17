"""Seekable 100 Hz modulation. Lookahead samples are fenced by track boundaries."""

import math

import numpy as np

from .audio.envelope import music_envelope
from .configuration import SOURCES


def envelope(x, attack, release, level=0.0):
    up, down = [-math.expm1(-0.01 / t) if t else 1 for t in (attack, release)]
    out = np.empty(len(x), dtype="f")
    for i, v in enumerate(x.tolist()):
        level += (v - level) * (up if v > level else down)
        out[i] = level
    return out


def source(data, name):
    k = SOURCES.index(name)
    if k == 8:
        x = np.zeros(len(data["features"]))
        x[np.rint(data["onsets"] * 100).astype(int)] = 1
        return x
    if k >= 9:
        return np.clip(data["curves"][:, k - 9] + (0.45 if k == 11 else 0), 0, 1)
    x = data["features"][:, k]
    return np.clip(x / max(0.001, float(np.quantile(x, 0.97)), float(x.max()) * 0.2), 0, 1)


class Response:
    def __init__(self, q, m):
        self.q = q
        self.strength = m["strength"] if m["enabled"] else 0
        self.maps = [r for r in m["mappings"] if r["enabled"]] if self.strength else []
        self.curves = []
        cache = {}
        for row in self.maps:
            seq = []
            for r, z in zip(q.rows, q.songs):
                key = (r["analysis"], row["source"], r["fade_in"], r["fade_out"], r["gain_db"])
                if key not in cache:
                    x = source(z, row["source"])
                    g = music_envelope(np.arange(len(x)) * 480, r["samples"], r["fade_in"], r["fade_out"])
                    cache[key] = np.clip(x * g * 10 ** (r["gain_db"] / 20), 0, 1)
                x = cache[key]
                ahead = np.arange(len(x)) + round(row["lookahead"] * 100)
                # Hold the final value through the remaining lookahead and release across the gap.
                v = x[np.minimum(ahead, len(x) - 1)]
                v = np.maximum(0, v - row["threshold"]) / max(1e-8, 1 - row["threshold"])
                seq.append(v)
            # Each track starts at the previous release level. Precompute once, never integrate while seeking.
            level = 0.0
            data = []
            for r, v in zip(q.rows, seq):
                c = np.empty(len(v) + 1, "f")
                c[0] = level
                c[1:] = envelope(v, row["attack"], row["release"], level)
                level = float(c[-1])
                data.append(c)
                if r["gap_samples"]:
                    level *= math.exp(-r["gap_samples"] / 48000 / max(0.001, row["release"]))
            self.curves.append(data)

    def levels(self, t):
        if not self.maps:
            return []
        i, x = self.q.where(t)
        r = self.q.rows[i]
        vals = []
        for m, c in zip(self.maps, self.curves):
            v = c[i]
            u = x * (len(v) - 1) / r["seconds"]
            k = min(int(u), len(v) - 2)
            level = float(v[k]) + (float(v[k + 1]) - float(v[k])) * (u - k)
            if t > r["end"]:
                level *= math.exp(-(t - r["end"]) / max(0.001, m["release"]))
            vals.append(level)
        return vals

    def apply(self, state, t):
        for r, v in zip(self.maps, self.levels(t)):
            n = r["target"]
            delta = self.strength * r["amount"] * v
            a = state[n]
            state[n] = min(r["max"], max(r["min"], a + delta if r["mode"] == "add" else a * (1 + delta)))
        return state
