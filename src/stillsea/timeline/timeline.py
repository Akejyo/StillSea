"""The clock is expressed in seconds. Frame evaluation never advances a simulation."""

import bisect

import numpy as np

from stillsea.paths import SCENE as CONFIG
from stillsea.paths import read

from ..audio.envelope import RATE, music_envelope
from ..audio.features import BANDS
from .aurora import Evolution
from .environment import World, ease
from .optics import controls

KEYS = (
    "Song",
    "WaveA",
    "Galaxy",
    "Meteor",
    "WaveB",
    "SkyTint",
    "Air",
    "Light",
    "Veil",
    "SeaTint",
    "Surface",
    "Mist",
    "RangeCtl",
    "Optics",
    "Scatter",
    "Warm",
    "SunCtl",
    "Glint",
    "MorphA",
    "MorphB",
    "MorphC",
    "MorphD",
    "MorphE",
    "MorphF",
)
BYTES = 16 * len(KEYS)


class Timeline:
    def __init__(self, manifest, cache):
        self.info = manifest
        self.rows = self.info["rows"]
        self.starts = [r["start"] for r in self.rows]
        self.total = self.info["total"]
        self.settings = self.info["settings"]
        self.gaps = self.info["gaps"]
        self.reload()
        self.songs = []
        self.events = [[], []]
        self.switches = dict(swells=True, meteors=False, aurora=True, stars=True, enhance=True)
        shared = {}
        for r in self.rows:
            data = None
            if r.get("analysis"):
                name = r["analysis"]
                if name not in shared:
                    with np.load(cache / name) as z:
                        shared[name] = {k: z[k] for k in z.files}
                data = shared[name]
                for events, key, spacing in zip(self.events, ["waves", "stars"], [2.8, 8.5]):
                    for time, level, seed in data[key]:
                        t = r["start"] + float(time)
                        if not events or t - events[-1][0] >= spacing:
                            events.append((t, float(level), int(seed) + self.settings["seed"] - 42))
            self.songs.append(data)

    def reload(self):
        cfg = read(CONFIG / "world.json")
        if len(self.rows) == 1:
            cfg["keys"] = []
        arc = read(CONFIG / "aurora.json")
        if self.info.get("v2"):
            from stillsea.paths import ROOT

            cfg.update(keys=[], styles=read(ROOT / "presets/styles.json"))
            styled = [dict(r, id=r["style"]) for r in self.rows]
            joins = {}
            for a, g, b in zip(styled, self.gaps, styled[1:]):
                duration = min(
                    self.info["transition"], g["seconds"] + 0.96 * min(a["seconds"], b["seconds"])
                )
                joins[g["id"]] = dict(gap=g["seconds"], duration=duration, curve="smoother")
            world = World(styled, self.gaps, cfg, dict(default={}, joins=joins))
            arc["keys"] = [dict(time=0)]
        else:
            world = World(self.rows, self.gaps, cfg, read(CONFIG / "transitions.json"))
        optical = read(CONFIG / "horizon.json")
        controls(optical, 1.0)
        response = read(CONFIG / "response.json")
        if (
            min(response["attack"], response["release"], response["edge_seconds"]) <= 0
            or len(response["natural"]) != 3
        ):
            raise ValueError("response")
        self.evolution = Evolution(self.rows, arc)
        self.world, self.optical, self.response = world, optical, response

    def interlude(self, t):
        i = max(0, bisect.bisect_right(self.starts, t) - 1)
        return (
            self.gaps[i]
            if i < len(self.gaps) and self.gaps[i]["start"] <= t < self.gaps[i]["end"]
            else None
        )

    def music_gain(self, t):
        i, x = self.where(t)
        r = self.rows[i]
        if self.interlude(t) or not r["source"]:
            return 0.0
        if not r["fade_in"] and not r["fade_out"]:
            return 1.0
        return float(
            music_envelope(
                min(r["samples"] - 1, round(x * RATE)), r["samples"], r["fade_in"], r["fade_out"]
            )
        )

    def event_gain(self, t):
        if self.interlude(t):
            return 0.0
        i, x = self.where(t)
        edge = self.response["edge_seconds"]
        return ease(x / edge) * ease((self.rows[i]["seconds"] - x) / edge)

    def where(self, t):
        i = max(0, bisect.bisect_right(self.starts, t) - 1)
        return i, max(0.0, min(t - self.starts[i], self.rows[i]["seconds"]))

    def EvaluateWorldState(self, timeSeconds):
        return self.world.evaluate(timeSeconds)

    def _sample(self, t, name):
        i, s = self.where(t)
        natural = np.array(self.response["natural"]) if name == "curves" else np.zeros(len(BANDS))
        gap = self.interlude(t)
        if name != "curves" and gap:
            return natural

        def sample(j, x):
            z = self.songs[j]
            if z is None:
                return natural
            a = z[name]
            p = max(0, min(len(a) - 1, x * 100))
            k = int(p)
            return a[k] + (a[min(k + 1, len(a) - 1)] - a[k]) * (p - k)

        if name != "curves":
            return sample(i, s) * self.music_gain(t)
        # Let the movement relax toward still water between tracks. The
        # music is already off during an interlude, so no future attack
        # is sampled until the next actual start.
        if gap:
            duration = min(gap["seconds"] * 0.8, self.response["release"])
            u = ease((t - gap["start"]) / duration)
            return natural + (sample(i, self.rows[i]["seconds"]) - natural) * (1 - u) * self.music_gain(
                gap["start"] - 1 / RATE
            )
        value = sample(i, s)
        if i > 0:
            start = natural if self.gaps[i - 1]["seconds"] else sample(i - 1, self.rows[i - 1]["seconds"])
            value = start + (value - start) * ease(s / self.response["attack"])
        return natural + (value - natural) * self.music_gain(t)

    def EvaluateMusicState(self, timeSeconds):
        t = timeSeconds
        i, x = self.where(t)
        d = self.songs[i]

        def bands(at):
            return dict(zip(BANDS, map(float, self._sample(at, "features"))))

        out = bands(t)
        out["gain"] = self.music_gain(t)
        out["ahead"] = {ms: bands(t + ms / 1000) for ms in self.settings["lookahead_ms"]}
        out["onset"] = False
        if d is not None and not self.interlude(t):
            k = d["onsets"].searchsorted(x - 0.01)
            out["onset"] = bool(out["gain"] > 0.05 and k < len(d["onsets"]) and d["onsets"][k] <= x)
        return out

    def frame(self, t, sim=None, world=None, events=True, strength=None):
        t = min(max(0.0, t), self.total)
        sim = t if sim is None else sim
        w = self.world.evaluate(t if world is None else world)
        x = self._sample(t, "curves") if events else self.response["natural"]
        b = np.zeros((len(KEYS), 4), "<f")
        flag = self.switches
        b[0, :3] = [sim, x[0], x[1]] if flag["aurora"] else [sim, 0.5, 0.5]
        b[2, :3] = [x[2], w["StarIntensity"] * flag["stars"], flag["enhance"]]
        waves, stars = self.events
        if events and flag["swells"]:
            end = bisect.bisect_right(waves, (t, 2.0))
            for j in range(max(0, end - 2), end):
                start, power, seed = waves[j]
                if t - start < 5.4:
                    # Decline new attacks deterministically while existing waves decay.
                    gain = self.music_gain(start)
                    if gain > 0.02:
                        b[1 if j % 2 == 0 else 4, :3] = [t - start, power * gain, seed % 997 * 0.107]
        if events and flag["meteors"]:
            j = bisect.bisect_right(stars, (t + 0.58, 2.0)) - 1
            if j >= 0:
                start, power, seed = stars[j]
                gain = self.music_gain(start)
                roll = ((seed * 2654435761) & 0xFFFFFFFF) / 4294967296.0
                if t - start < 0.64 and roll < gain:
                    b[3, :3] = [t - start, power * gain, seed % 997]
        b[5, :3] = w["SkyColor"]
        b[6, :3] = [w[k] for k in ("MoonVisibility", "MoonContrast", "AtmosphereDensity")]
        b[7, :3] = [w[k] for k in ("SkyBrightness", "AuroraIntensity", "AuroraCoverage")]
        b[8, :3] = w["AuroraColor"]
        b[9, :3] = w["OceanColor"]
        b[10, :3] = [w["OceanRoughness"], w["DawnProgress"], 0]
        b[10, 2] = self.event_gain(t) if events else 0.0
        b[3, 1] *= b[10, 2]
        b[10, 2] *= self.music_gain(t)
        b[11:18, :3] = controls(self.optical, w["Sunrise"])
        b[18:, :3] = self.evolution.packet(t if world is None else world, sim, strength)
        return b.tobytes()
