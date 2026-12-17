"""One absolute film clock for all segments."""

import bisect
import math
import struct
import wave

from ..export.encode import FPS


def escape(value):
    for c in "\\;#=":
        value = value.replace(c, "\\" + c)
    return value.replace("\n", " ").replace("\r", " ")


def fade(t, a, b):
    x = min(1.0, max(0.0, (t - a) / (b - a)))
    return x * x * x * (x * (x * 6 - 15) + 10)


def window(t, times):
    a, b, c, d = times
    return fade(t, a, b) * (1 - fade(t, c, d))


class Score:
    def __init__(self, q, paths, cfg, plates):
        self.paths = paths
        self.cfg = cfg
        self.q = q
        self.plates = plates
        q.switches["meteors"] = False
        self.rate = cfg["rate"]
        self.audio = paths.cache / q.info["mix"]
        with wave.open(str(self.audio)) as f:
            assert f.getparams()[:3] == (2, 2, self.rate)
            self.samples = f.getnframes()
        assert self.samples == round(q.total * self.rate)
        assert self.rate % FPS == 0
        self.spf = self.rate // FPS
        self.start = self.cfg["intro"]
        self.last = self.start + q.total
        self.total = self.last + self.cfg["outro"]
        self.count = math.ceil(self.total * FPS)
        self.albums = []
        for i, r in enumerate(q.rows):
            s = self.start + r["start"]
            gap = q.rows[i - 1]["gap_samples"] / self.rate if i else self.start
            self.albums.append((s, min(gap, self.cfg["album_leads"][0]), "Album-" + r["id"] + "-C"))

        self.leads = [s - lead for s, lead, _ in self.albums]

    def art(self, t):
        if not self.cfg["typography"]:
            return 0.0, 1.0, 0, []
        end = t - self.last
        visibility = fade(t, *self.cfg["world_in"]) * (1 - fade(end, *self.cfg["black"]))

        def plate(name, gains):
            v = self.plates[name]
            return v["ev"] * max(gains), visibility, v["index"], gains

        if self.cfg["title_cue"][0] <= t < self.cfg["title_cue"][-1]:
            return plate("Title-B", [window(t, self.cfg["title_cue"])])
        if self.cfg.get("v2"):
            page = int((t - 16) // 21)
            if 0 <= page < self.cfg["pages"]:
                x = t - page * 21
                cue = self.cfg["playlist_cue"]
                gains = [window(x, cue)]
                for i in range(min(8, len(self.q.rows) - page * 8)):
                    a = self.cfg["row_first"] + i * self.cfg["row_delay"]
                    gains.append(window(x, [a, a + self.cfg["row_rise"], *cue[2:]]))
                return plate(f"Playlist-{page + 1}-B", gains)
            i = bisect.bisect_right(self.leads, t) - 1
            if i >= 0:
                s, lead, name = self.albums[i]
                x = t - s
                length = min(self.q.rows[i]["seconds"], 15.0)
                if x < length:
                    return plate(
                        name,
                        [
                            window(
                                x,
                                [
                                    -min(lead, l),
                                    0 if lead else min(1.0, length / 3),
                                    length * 2 / 3,
                                    length,
                                ],
                            )
                            for l in self.cfg["album_leads"]
                        ],
                    )
            if self.cfg["ending"] and self.cfg["end_cue"][0] <= end < self.cfg["end_cue"][-1]:
                return plate("Ending-End-A", [window(end, self.cfg["end_cue"])])
            if self.cfg["artist"] and end >= self.cfg["credit_cue"][0]:
                return plate("Credits", [window(end, self.cfg["credit_cue"])])
            return 0.0, visibility, 0, []
        if self.cfg["playlist_cue"][0] <= t < self.cfg["playlist_cue"][-1]:
            cue = self.cfg["playlist_cue"]
            g = [window(t, cue)]
            for i in range(len(self.q.rows)):
                a = self.cfg["row_first"] + i * self.cfg["row_delay"]
                g.append(window(t, [a, a + self.cfg["row_rise"], cue[2], cue[3]]))
            return plate("Playlist-B", g)
        for s, lead, name in self.albums:
            x = t - s
            if -lead <= x < self.cfg["album_out"][1]:
                a, b = self.cfg["album_out"]
                return plate(
                    name,
                    [
                        window(x, [-min(lead, l), 0 if lead > 0 else 1, a, b])
                        for l in self.cfg["album_leads"]
                    ],
                )
        if self.cfg["end_cue"][0] <= end < self.cfg["end_cue"][-1]:
            return plate("Ending-End-A", [window(end, self.cfg["end_cue"])])
        if end >= self.cfg["credit_cue"][0]:
            return plate("Credits", [window(end, self.cfg["credit_cue"])])
        return 0.0, visibility, 0, []

    def clocks(self, n):
        t = n / FPS
        sim = t - self.start
        song = min(max(sim, 0.0), self.q.total)
        world = song
        return t, song, world, sim

    def packet(self, n):
        t, song, world, sim = self.clocks(n)
        exposure = 0
        if hasattr(self.q, "director"):
            scene, exposure = self.q.director.packet(song, sim)
        else:
            scene = self.q.frame(song, sim=sim, world=world, strength=self.cfg["strength"])
        assert scene[48:64] == bytes(16)
        ev, vis, idx, g = self.art(t)
        # Preserve the signed zero of legacy EV at fade endpoints.
        if hasattr(self.q, "director"):
            ev += exposure
        return scene + struct.pack("<16f", ev, vis, n, idx, *g, *([0.0] * (12 - len(g))))

    def packets(self, path, start, count):
        assert start >= 0 and start + count <= self.count
        with path.open("wb") as f:
            for n in range(start, start + count):
                f.write(self.packet(n))

    def chapters(self, path, start, count):
        t = start / FPS
        end = (start + count) / FPS
        meta = [
            ";FFMETADATA1",
            "title=" + escape(self.cfg["title"]),
            "artist=" + escape(self.cfg["artist"]),
            "comment=" + escape(self.cfg["subtitle"]),
        ]
        for r in self.q.rows:
            a = max(t, self.start + r["start"])
            b = min(end, self.start + r["end"])
            if a >= b:
                continue
            name = r["id"] + "  " + r["title"]
            name = escape(name)
            meta += [
                "[CHAPTER]",
                "TIMEBASE=1/48000",
                "START=" + str(round((a - t) * self.rate)),
                "END=" + str(round((b - t) * self.rate)),
                "title=" + name,
            ]
        path.write_text("\n".join(meta) + "\n", encoding="utf8")

    def master(self):
        path = self.paths.cache / "Master.wav"
        first = self.start * self.rate
        last = self.count * self.spf - first - self.samples
        part = path.with_suffix(".partial.wav")
        with wave.open(str(self.audio), "rb") as src, wave.open(str(part), "wb") as out:
            out.setparams(src.getparams())
            out.writeframesraw(bytes(first * 4))
            while buf := src.readframes(240000):
                out.writeframesraw(buf)
            out.writeframesraw(bytes(last * 4))
        part.replace(path)
        return path
