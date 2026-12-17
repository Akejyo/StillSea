"""World-space arc cues. No frame-to-frame integration."""

import bisect
import math

from .environment import ease


class Evolution:
    def __init__(self, rows, cfg):
        self.cfg = cfg
        self.force = None
        self.base = cfg["defaults"]
        self.seed = int(cfg["Seed"])
        starts = {r["id"]: r["start"] for r in rows}
        self.knots = {}
        for key in cfg["keys"]:
            if "song" in key and key["song"] not in starts:
                continue
            at = starts[key["song"]] if "song" in key else key["time"]
            at += key.get("offset", 0)
            vals = {**self.base, **cfg["poses"].get(key.get("pose"), {}), **key.get("values", {})}
            if not all(math.isfinite(x) for x in vals.values()):
                raise ValueError("non-finite arc")
            if (
                min(vals[x] for x in ("ArcWidth", "ArcSpread", "ArcDistance", "FlowSpeed", "FoldScale"))
                <= 0
            ):
                raise ValueError("invalid arc scale")
            self.knots[at] = vals
        self.times = sorted(self.knots)
        if not self.times or cfg["DriftSeconds"] <= 0:
            raise ValueError("missing aurora cues")
        self.phase = [self.times[0] * (self.knots[self.times[0]]["FlowSpeed"] - 1)]
        for a, b in zip(self.times, self.times[1:]):
            self.phase.append(
                self.phase[-1]
                + (b - a) * (0.5 * (self.knots[a]["FlowSpeed"] + self.knots[b]["FlowSpeed"]) - 1)
            )

    def noise(self, t):
        i = math.floor(t)

        def h(j):
            n = (j * 0x9E3779B1 + self.seed) & 0xFFFFFFFF
            n = ((n ^ (n >> 16)) * 0x7FEB352D) & 0xFFFFFFFF
            n = ((n ^ (n >> 15)) * 0x846CA68B) & 0xFFFFFFFF
            return ((n ^ (n >> 16)) / 2147483648) - 1.0

        return h(i) + (h(i + 1) - h(i)) * ease(t - i)

    def pose(self, t):
        t += self.cfg["TimeOffset"]
        i = bisect.bisect_right(self.times, t) - 1
        if i < 0:
            return self.knots[self.times[0]]
        a = self.times[i]
        if i + 1 == len(self.times):
            return self.knots[a]
        b = self.times[i + 1]
        u = ease((t - a) / (b - a))
        return {k: v + (self.knots[b][k] - v) * u for k, v in self.knots[a].items()}

    def local_delta(self, t):
        # Definite integral of speed minus one on the simulation clock.
        i = max(0, bisect.bisect_right(self.times, t) - 1)
        a = self.times[i]
        dt = t - a
        f = self.knots[a]["FlowSpeed"]
        s = self.phase[i] + dt * (f - 1)
        if dt > 0 and i + 1 < len(self.times):
            b = self.times[i + 1]
            x = dt / (b - a)
            s += dt * (self.knots[b]["FlowSpeed"] - f) * x**3 * (2.5 - 3 * x + x * x)
        return s

    def packet(self, t, sim, strength=None):
        c = self.cfg
        if strength is None:
            strength = self.force
        if strength is None:
            strength = c["MacroEvolutionStrength"] if c["MacroEvolutionEnabled"] else 0.0
        strength = max(0.0, min(1.0, strength))
        p = self.pose(t)
        z = (t + c["TimeOffset"]) / c["DriftSeconds"]
        u = self.noise(z) * p["Drift"]
        v = self.noise(z * 0.731 + 47.23) * p["Drift"] if p["Drift"] else 0.0
        return [
            [strength, p["ArcOffset"] + 0.18 * u, math.radians(p["ArcOrientation"] + v * 6)],
            [p["ArcCurvature"] + 0.033 * v, p["ArcWidth"], p["ArcDistance"] + 0.08 * u],
            [p["ArcSpread"], p["FoldScale"], p["FoldStrength"]],
            [p["BranchStrength"], p["Fragmentation"], p["Coverage"]],
            [p["Activity"], p["Curl"] + 0.37 * u, p["Withdrawal"]],
            [self.local_delta(sim), self.seed % 991 * 0.137, v],
        ]
