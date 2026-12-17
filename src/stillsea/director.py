"""Evaluate version 2 into the existing 24 scene vectors and post EV."""

import math

import numpy as np

from .direction import Direction, weight
from .modulation import Response


def pair(x, y):
    return round(x) + 4096 * round(y)


def rgb(v):
    return sum(round(x * 127) << (8 * i) for i, x in enumerate(v))


class Director:
    def __init__(self, q, settings):
        self.q = q
        self.settings = settings
        self.direction = Direction(q, settings)
        self.response = Response(q, settings["music_response"])

        self.local = []
        for edit in settings.get("occurrence_edits", []):
            row = next((r for r in q.rows if r["instance"] == edit["track"]), None)
            if not row:
                raise ValueError("Unknown occurrence: " + edit["track"])
            edge = min(edit["edge_seconds"], row["seconds"] / 2)
            self.local.append((row["start"], row["end"], edge, edit["aurora_factor"]))

    def state(self, t):
        v = self.response.apply(self.direction.state(t), t)
        for a, b, edge, factor in self.local:
            if a < t < b:
                u = min(1.0, (t - a) / edge, (b - t) / edge)
                v["aurora.intensity"] *= 1 + (factor - 1) * weight(u, "smootherstep")[0]
        return v

    def packet(self, t, sim):
        v = self.state(t)
        strength = self.response.strength
        # Keep the production event and optical evaluator. Suppress its music reads entirely at zero.
        b = (
            np.frombuffer(self.q.frame(t, sim=sim, world=t, events=bool(strength), strength=0.74), "<f4")
            .reshape(24, 4)
            .copy()
        )
        for i, j, neutral in [(0, 1, 0.31), (0, 2, 0.5), (2, 0, -0.25)]:
            b[i, j] = neutral + (b[i, j] - neutral) * strength
        b[10, 2] = min(1.5, b[10, 2] * v["ocean.music"] * strength)
        b[2, 1] = v["sky.stars"]
        b[5, :3] = v["sky.color"]
        b[6, :3] = v["moon.visibility"], v["moon.contrast"], v["atmosphere.density"]
        b[7, :3] = v["sky.brightness"], v["aurora.intensity"], v["aurora.coverage"]
        b[8, :3] = v["aurora.color"]
        b[9, :3] = v["ocean.color"]
        b[10, :2] = v["ocean.roughness"], v["atmosphere.dawn"]
        b[11, 1:3] *= v["atmosphere.fog"]
        b[15, :3] = v["atmosphere.warmth"]
        b[16, 1] = v["atmosphere.sunrise"]
        clock = self.direction.clock
        flow = clock("aurora.flow_speed", sim)
        drift = clock("aurora.drift_speed", sim) / self.q.evolution.cfg["DriftSeconds"]
        sea = clock("ocean.wave_speed", sim)
        seed = self.direction.seed
        noise = self.q.evolution.noise
        u = 0.12 * noise(drift + seed * 0.03)
        z = 0.12 * noise(0.731 * drift + 47.23 + seed * 0.03)
        b[18:24, :3] = [
            [0.74, v["aurora.offset"] + 0.18 * u, math.radians(v["aurora.orientation"] + z * 6)],
            [v["aurora.curvature"] + 0.033 * z, v["aurora.width"], v["aurora.distance"] + 0.08 * u],
            [v["aurora.spread"], v["aurora.fold_scale"], v["aurora.fold_strength"]],
            [v["aurora.branches"], v["aurora.fragmentation"], v["aurora.aperture"]],
            [v["aurora.activity"], v["aurora.curl"] + 0.37 * u, v["aurora.withdrawal"]],
            [(flow - sim) / 0.74, seed % 991 * 0.137, z],
        ]
        b[:, 3] = [
            2,
            sea,
            v["camera.pitch"],
            0,
            v["ocean.wave_strength"],
            rgb(v["sky.horizon"]),
            v["moon.scale"],
            pair((90 + v["moon.azimuth"]) * 20, (60 + v["moon.elevation"]) * 20),
            rgb(v["moon.tint"]),
            pair((1.5 + v["moon.phase"]) * 1000, v["moon.edge"] * 1000),
            pair(v["atmosphere.low"] * 1000, v["atmosphere.high"] * 1000),
            pair(v["moon.brightness"] * 1000, v["atmosphere.scattering"] * 1000),
            v["sky.nebula"],
            v["ocean.reflection_strength"],
            v["ocean.disturbance"],
            pair(v["ocean.moon_reflection"] * 1000, v["ocean.aurora_reflection"] * 1000),
            v["ocean.glints"],
            pair(v["camera.height"] * 1000, v["camera.fov"] * 20),
            rgb(v["sky.zenith"]),
            v["post.contrast"],
            v["post.saturation"],
            v["post.highlights"],
            v["post.temperature"],
            rgb(v["sky.nebula_tint"]),
        ]
        return b.tobytes(), v["post.exposure"]
