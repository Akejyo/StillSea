"""Analytic, audio and validation checks."""

import tempfile
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from stillsea.audio.playlist import playlist
from stillsea.configuration import CURVES
from stillsea.direction import Track, resolve
from stillsea.director import Director
from stillsea.modulation import source
from stillsea.paths import Paths, write
from stillsea.project import load
from stillsea.timeline.timeline import Timeline


class TestDirection(unittest.TestCase):
    def test_phase(self):
        for curve in CURVES:
            speed = Track("aurora.flow_speed", {0: (0.2, curve), 5: (1.6, curve)}, 1)
            for t in (-1, 1.3, 2.5, 4.99, 6):
                eps = 1e-5
                self.assertAlmostEqual(
                    (speed.at(t + eps, True) - speed.at(t - eps, True)) / (2 * eps), speed.at(t), places=4
                )
            self.assertLess(abs(speed.at(5.00001, True) - speed.at(4.99999, True)), 0.0001)
        angle = Track("aurora.orientation", {0: (170, "linear"), 10: (-170, "linear")}, 0)
        self.assertEqual(abs(angle.at(5)), 180)
        for span in [300, 900, 3600, 7200]:
            q = SimpleNamespace(total=span)
            self.assertEqual(resolve({"progress": 0.6}, q, "at"), span * 0.6)

    def test_configuration_and_envelopes(self):
        with tempfile.TemporaryDirectory(dir=Paths().root) as folder:
            base = Path(folder)
            rate = 48000
            config = base / "test.json"

            def song(i, x):
                f = base / (str(i) + ".wav")
                with wave.open(str(f), "wb") as out:
                    out.setparams((1, 2, rate, 0, "NONE", ""))
                    out.writeframes((16000 * x).astype("<i2").tobytes())
                return dict(id=str(i), file=f.name)

            t = np.arange(rate * 3) / rate
            bass = np.sin(2 * np.pi * 110 * t)
            constant = np.sin(2 * np.pi * 110 * np.arange(rate * 30) / rate)
            waves = [
                np.zeros_like(t),
                np.eye(1, len(t), rate)[0],
                bass,
                np.sin(2 * np.pi * 6600 * t) * ((t > 1) & (t < 1.3)),
                bass * t / 3,
                bass * (1 - t / 3),
                constant,
            ]
            rows = [song(i, x) for i, x in enumerate(waves)]

            def spec(**kwargs):
                write(config, dict(version=2, tracks=rows, gap=0.4, **kwargs))
                return load(config)

            cfg = spec(
                music_response=dict(
                    strength=1,
                    mappings=[
                        dict(
                            source="bass",
                            target="ocean.reflection_strength",
                            amount=0.6,
                            lookahead=0.5,
                            attack=0.1,
                            release=0.2,
                        ),
                        dict(
                            source="high",
                            target="aurora.intensity",
                            mode="multiply",
                            amount=-0.5,
                            lookahead=0.1,
                            attack=0.05,
                            release=0.3,
                        ),
                    ],
                )
            )
            cfg["_padding"] = 0
            q = Timeline(playlist(cfg, base, base), base)
            d = Director(q, cfg["_controls"])

            def at(i, x, k=0):
                return d.response.levels(q.rows[i]["start"] + x)[k]

            self.assertEqual(at(0, 2.99), 0)
            self.assertGreater(source(q.songs[1], "flux").max(), 0.5)
            self.assertGreater(at(2, 2), 0.8)
            self.assertGreater(at(3, 1.1, 1), 0.7)
            self.assertGreater(at(4, 2), at(4, 0.4))
            self.assertGreater(at(5, 0.4), at(5, 2.0))
            self.assertLess(abs(at(6, 12) - at(6, 25)), 0.02)
            self.assertLess(at(2, 3.35), at(2, 2.95))
            self.assertGreater(at(3, 0.99, 1), at(3, 0.75, 1))
            self.assertAlmostEqual(resolve(dict(track="1", from_end=0.25), q, "x"), q.rows[1]["end"] - 0.25)
            n = 8.25
            ref = d.packet(n, n)
            d.packet(n + 3, n + 3)
            self.assertEqual(d.packet(n, n), ref)
            self.assertEqual(Director(q, cfg["_controls"]).packet(n, n), ref)
            off = Director(q, spec(music_response="off")["_controls"])
            self.assertFalse(off.response.curves)
            self.assertNotEqual(off.packet(n, n), ref)
            self.assertNotEqual(off.packet(n, n), off.packet(n, n + 0.5))
            for arg, where in [
                ({"scene": {"moon": {"visibility": float("nan")}}}, "scene.moon.visibility"),
                ({"scene": {"aurora": {"intensite": 1}}}, "scene.aurora.intensite"),
                ({"scene": "missing"}, "scene.preset"),
                ({"scene": {"sky": {"color": "green"}}}, "scene.sky.color"),
                (
                    {
                        "direction": {
                            "keyframes": [
                                dict(at={"track": "bad", "seconds": 0}, values={"moon.visibility": 1})
                            ]
                        }
                    },
                    "track",
                ),
                (
                    {
                        "direction": {
                            "keyframes": [dict(at={"progress": 1.4}, values={"moon.visibility": 1})]
                        }
                    },
                    "progress",
                ),
                (
                    {
                        "direction": {
                            "keyframes": [dict(at={"progress": 0.1}, values={"moon.visibility": 1})] * 2
                        }
                    },
                    "conflict",
                ),
                ({"music_response": {"mappings": [dict(source="bass", target="fake")]}}, "target"),
            ]:
                with self.assertRaisesRegex(ValueError, where):
                    Director(q, spec(**arg)["_controls"])
            write(base / "cycle.json", "cycle.json")
            with self.assertRaisesRegex(ValueError, "cyclic"):
                spec(scene="cycle.json")
            self.assertEqual(off.direction.state(0), off.direction.state(q.total))


if __name__ == "__main__":
    unittest.main()
