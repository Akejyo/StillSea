import tempfile
import unittest
from pathlib import Path
from stillsea.paths import read, write
from stillsea.studio.schema import validate
from stillsea.studio.sources import clone, retime
from stillsea.studio import token
from stillsea.studio.story import intervals, locate
from stillsea.preview import select
from stillsea.project import load


class Studio(unittest.TestCase):
    def test_v2(self):
        x = dict(version=2, tracks=[dict(file="a.wav")])
        validate(x)
        for changes in [
            dict(typo=True),
            dict(directory="."),
            dict(occurrence_edits=[dict(track="x", aurora_factor=2)]),
            dict(music_response={"mappings": [{"target": "invalid", "source": "rms"}]}),
            dict(
                direction={"keyframes": [{"at": {"seconds": 3, "progress": 0}, "values": {"sky.stars": 2}}]}
            ),
        ]:
            with self.assertRaises(ValueError):
                validate({**x, **changes})

    def test_identity(self):
        for x in ["../", "a" * 31, "x" * 32, "0" * 32 + "\n"]:
            with self.assertRaises(ValueError):
                token(x)
        rows = [dict(instance=x, title="dup") for x in ("02", "x")]
        self.assertEqual(select(rows, "id:02"), 0)
        self.assertEqual(select(rows, "02"), 1)
        with self.assertRaises(ValueError):
            select(rows, "dup")

    def test_split_and_relink(self):
        with tempfile.TemporaryDirectory() as f:
            root = Path(f)
            inp = root / "星 & 海"
            inp.mkdir()
            (inp / "song.wav").write_bytes(b"fixture")
            write(inp / "p.json", dict(tracks=[dict(file="song.wav", id="echo")]))
            spec = dict(version=2, playlist="p.json", artist="")

            def new(i):
                v = root / str(i)
                v.mkdir()
                return v

            a, b, c, d = map(new, range(4))
            media = clone(spec, inp, a, [inp], {})
            self.assertEqual(load(a / "project.json")["artist"], "")
            copy = read(a / "project.json")
            self.assertEqual(copy["playlist"], "playlist.json")
            (inp / "song.wav").rename(inp / "moved.wav")
            with self.assertRaises(ValueError):
                clone(copy, a, b, [inp], {}, media)
            clone(copy, a, c, [inp], {"relink": {"audio1": str(inp / "moved.wav")}}, media)
            self.assertEqual(load(c / "project.json")["tracks"][0]["id"], "echo")
            with self.assertRaises(ValueError):
                clone(dict(spec, playlist="../0/playlist.json"), inp, d, [inp], {})

    def test_move(self):
        at = {"track": "x", "progress": 0.6}
        d = {"keyframes": [{"at": at, "values": {"sky.stars": 1, "atmosphere.dawn": 0}}]}
        x = retime(d, {"from": at, "to": {"track": "x", "progress": 0}, "channels": ["atmosphere.dawn"]})
        self.assertEqual(x["keyframes"][0], {"at": at, "values": {"sky.stars": 1}})
        self.assertEqual(x["keyframes"][1]["values"], {"atmosphere.dawn": 0})

    def test_reel(self):
        info = dict(music_start=0, frames=720, rows=[dict(film_start=0, film_end=30, instance="x")])
        x = intervals(info, {}, dict(mode="story", ranges=[[120, 180], [0, 48], [40, 72]]))
        self.assertEqual([i["review"] for i in x], [[0, 72], [72, 132]])
        self.assertEqual(locate(dict(ranges=x), 3)["film_frame"], 120)
        with self.assertRaises(ValueError):
            locate(dict(ranges=x), 5.5)
        self.assertEqual(intervals(info, {}, dict(mode="story"))[0]["frames"], 720)
        with self.assertRaises(ValueError):
            intervals(info, {}, dict(mode="story", ranges=[[1, 999]]))
