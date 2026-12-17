"""Independent C1 envelopes, sampled by absolute world time in seconds."""

from math import cos, isfinite, pi

import numpy as np


def ease(t, name="smoother"):
    u = min(1.0, max(0.0, t))
    if name == "smooth":
        return u * u * (3.0 - 2.0 * u)
    if name == "smoother":
        return u * u * u * (10.0 + u * (-15.0 + 6.0 * u))
    if name == "ease":
        return 0.5 - 0.5 * cos(pi * u)
    raise ValueError("unknown C1 curve " + name)


def absolute(v, default):
    if v is None:
        return default
    if isinstance(v, str):
        t = 0.0
        for part in v.split(":"):
            t = t * 60 + float(part)
        return t
    return float(v)


class World:
    def __init__(self, rows, gaps, cfg, plan):
        self.defaults = cfg["defaults"]
        self.cues = {}
        self.styles = cfg["styles"]
        self.join_windows = {}
        self.channels = {k: [] for k in self.defaults}
        self.first = {**self.defaults, **self.styles.get(rows[0]["id"], {})}
        prior = self.first
        for r, gap, target in zip(rows, gaps, rows[1:]):
            tag = gap["id"]
            opts = {**plan["default"], **plan["joins"].get(tag, {})}
            if abs(gap["seconds"] - opts["gap"]) > 1 / 48000:
                raise ValueError("Gap length changed. Prepare again.")
            center = gap["center"]
            a = absolute(opts.get("start"), center - opts["duration"] / 2)
            b = absolute(opts.get("end"), center + opts["duration"] / 2)
            self.join_windows[tag] = (a, b)
            nxt = {**self.defaults, **self.styles.get(target["id"], {})}
            for k in self.defaults:
                tune = {**plan.get("parameters", {}).get(k, {}), **opts.get("parameters", {}).get(k, {})}
                mid = (a + b) * 0.5 + tune.get("offset", 0)
                half = tune.get("duration", b - a) / 2
                x = absolute(tune.get("start"), mid - half)
                y = absolute(tune.get("end"), mid + half)
                self.add(k, x, y, prior[k], nxt[k], tune.get("curve", opts["curve"]))
            prior = nxt
        # Preserve the original entry and closing cues without any hard switch.
        byid = {r["id"]: r for r in rows}
        for key in cfg.get("keys", []):
            at = key["at"]
            if isinstance(at, dict):
                if at["song"] not in byid:
                    continue
                r = byid[at["song"]]
                t = r["start"] + at.get("offset", 0) + at.get("fraction", 0) * r["seconds"]
            else:
                t = absolute(at, 0)
            vals = {**cfg["styles"].get(key.get("style"), {}), **key.get("values", {})}
            # Keys within holds can be edited independently of cross-song windows.
            for k, v in vals.items():
                if k not in self.channels:
                    raise KeyError(k)
                seq = self.channels[k]
                if any(a < t < b for a, b, *_ in seq):
                    raise ValueError("cue inside transition " + k)
                self.cues.setdefault(k, []).append((t, v, key.get("curve", "smooth")))
        for k, keys in self.cues.items():
            knots = {}
            for a, b, v, w, kind in self.channels[k]:
                knots[a] = (v, kind)
                knots[b] = (w, "smooth")
            for t, v, kind in keys:
                knots[t] = (v, kind)
            ordered = sorted(knots)
            self.channels[k] = []
            if ordered and ordered[0] == 0:
                self.first[k] = knots[0][0]
            for a, b in zip(ordered, ordered[1:]):
                self.add(k, a, b, knots[a][0], knots[b][0], knots[a][1])

    def add(self, k, a, b, v, w, kind):
        if not isfinite(a + b) or a < 0 or b <= a:
            raise ValueError("invalid window " + k)
        seq = self.channels[k]
        if seq and a < seq[-1][1]:
            raise ValueError("overlapping windows " + k)
        for x in (v, w):
            if (
                np.shape(x) != np.shape(self.defaults[k])
                or not np.isfinite(x).all()
                or np.any(np.array(x) < 0)
            ):
                raise ValueError(k)
        ease(0.2, kind)
        seq.append((a, b, v, w, kind))

    def evaluate(self, t):
        out = self.first.copy()
        for k, seq in self.channels.items():
            for a, b, v, w, kind in seq:
                if t < a:
                    break
                if t >= b:
                    out[k] = w
                    continue
                u = ease((t - a) / (b - a), kind)
                # Linear RGB multipliers keep weighted luminance between the endpoints.
                # Preserve the stronger color's saturation without changing that luminance.
                if isinstance(v, list):
                    rgb = [x + (y - x) * u for x, y in zip(v, w)]
                    if k == "AuroraColor":
                        lum = lambda c: 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
                        l = lum(rgb)
                        if l > 1e-7:
                            sat = lambda c: 1.0 - min(c) / max(lum(c), 1e-7)
                            target = sat(v) * (1.0 - u) + sat(w) * u
                            s = sat(rgb)
                            gain = 1 + min(0.18, max(0, target - s) / (s + 0.02)) * 16 * u * u * (1 - u) * (
                                1 - u
                            )
                            rgb = [max(0, l + (c - l) * gain) for c in rgb]
                            norm = l / max(1e-8, lum(rgb))
                            rgb = [x * norm for x in rgb]
                    out[k] = rgb
                else:
                    out[k] = v + (w - v) * u
                break
        return out
