"""Random-access cue tracks with closed-form time integrals."""

from bisect import bisect_right

from .parameters import REG
from .project import number, string


def resolve(at, q, path):
    row = None
    if "track" in at:
        key = string(at["track"], path + ".track")
        row = next((r for r in q.rows if r["instance"] == key), None)
        if row is None:
            raise ValueError(path + ".track: unknown " + key)
    span = row["seconds"] if row else q.total
    keys = set(at) - {"track"}
    if len(keys) != 1:
        raise ValueError(path + ": choose seconds, progress or from_end")
    k = keys.pop()
    v = number(at[k], path + "." + k, 0, 1 if k == "progress" else span)
    return (row["start"] if row else 0) + (
        span * v if k == "progress" else span - v if k == "from_end" else v
    )


def weight(u, kind):
    if kind == "linear":
        return u, u * u / 2
    if kind == "hold":
        return 0.0, 0.0
    if kind == "smoothstep":
        return u * u * (3 - 2 * u), u**3 * (1 - 0.5 * u)
    if kind == "smootherstep":
        return u**3 * (10 - 15 * u + 6 * u * u), u**4 * (2.5 - 3 * u + u * u)
    if kind == "ease-in":
        return u * u, u**3 / 3
    if kind == "ease-out":
        return u * (2 - u), u * u - u**3 / 3
    if u < 0.5:
        return 2 * u * u, 2 * u**3 / 3
    return 1 - 2 * (1 - u) ** 2, u - 0.5 + 2 * (1 - u) ** 3 / 3


def blend(n, a, b, k):
    if isinstance(a, list):
        rgb = [x + (y - x) * k for x, y in zip(a, b)]
        if n == "aurora.color":

            def lum(v):
                return sum(x * y for x, y in zip(v, [0.2126, 0.7152, 0.0722]))

            def sat(v):
                return 1 - min(v) / max(lum(v), 1e-7)

            l = lum(rgb)
            if l > 1e-7:
                diff = max(0, sat(a) * (1 - k) + sat(b) * k - sat(rgb))
                gain = 1 + min(0.18, diff / (sat(rgb) + 0.02)) * 16 * k * k * (1 - k) ** 2
                rgb = [max(0, l + (v - l) * gain) for v in rgb]
                rgb = [min(2, v * l / max(1e-8, lum(rgb))) for v in rgb]
        return rgb
    if n == "aurora.orientation":
        return (a + ((b - a + 180) % 360 - 180) * k + 180) % 360 - 180
    return a + (b - a) * k


class Track:
    def __init__(self, name, knots, base):
        self.name = name
        self.data = sorted(knots.items())
        if self.data[0][0] > 0:
            self.data.insert(0, (0, (base, "smootherstep")))
        self.times = [t for t, _ in self.data]
        self.area = [0.0]
        if name.endswith("speed"):
            for i, (a, (x, c)) in enumerate(self.data[:-1]):
                b, (y, _) = self.data[i + 1]
                self.area.append(self.area[-1] + (b - a) * (x + (y - x) * weight(1, c)[1]))

    def at(self, t, integral=False):
        i = max(0, bisect_right(self.times, t) - 1)
        a, (x, c) = self.data[i]
        if i + 1 == len(self.times) or t < 0:
            return self.area[i] + (t - a) * x if integral else x
        b, (y, _) = self.data[i + 1]
        w, j = weight((t - a) / (b - a), c)
        if integral:
            return self.area[i] + x * (t - a) + (y - x) * (b - a) * j
        return blend(self.name, x, y, w)


class Direction:
    def __init__(self, q, settings):
        self.q = q
        self.base = settings["base"]
        self.seed = settings["direction"]["seed"]
        self.resolved = []
        knots = {}
        for i, k in enumerate(settings["direction"]["keyframes"]):
            path = f"direction.keyframes[{i}]"
            t = round(resolve(k["at"], q, path + ".at"), 9)
            self.resolved.append(dict(seconds=t, values=k["values"], curve=k["curve"]))
            for name, v in k["values"].items():
                channel = knots.setdefault(name, {})
                if t in channel:
                    raise ValueError(path + ".values." + name + ": conflicting time")
                channel[t] = (v, k["curve"])
        base = self.foundation(0)
        self.tracks = {k: Track(k, seq, base[k]) for k, seq in knots.items()}

    def foundation(self, t):
        world = self.q.world.evaluate(t)
        return {k: world.get(r["world"], r["default"]) for k, r in REG.items()} | self.base

    def state(self, t):
        return self.foundation(t) | {n: track.at(t) for n, track in self.tracks.items()}

    def clock(self, n, sim):
        if n not in self.tracks:
            return sim * self.base.get(n, REG[n]["default"])
        return self.tracks[n].at(sim, True)
