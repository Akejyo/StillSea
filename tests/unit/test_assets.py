"""Offline, including a simulated short response. No astronomy downloads."""

import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from stillsea.assets.cache import Cache, bind
from stillsea.assets.download import acquire, official
from stillsea.assets.manifest import manifest, selection
from stillsea.assets.moon import encode_slope
from stillsea.assets.verification import space, verify
from stillsea.paths import Paths, sha, write
from stillsea.progress import exclusive
from stillsea.project import load


class TestAssets(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=Paths().root)
        self.addCleanup(tmp.cleanup)
        self.p = Paths(Path(tmp.name) / "星の海 独立 Test")
        self.atlas = manifest("astronomical")
        self.item = self.atlas["files"][0]

    def test_manifest_and_slope(self):
        self.assertEqual(
            [i["size"] for i in self.atlas["files"]], [[4096, 2048], [5760, 2880], [4096, 2048]]
        )
        for i in self.atlas["files"]:
            self.assertTrue(i["url"].endswith("/" + i["name"]))
            self.assertEqual(len(bytes.fromhex(i["sha256"])), 32)
        for url in ("http://assets.science.nasa.gov/", "https://example.org/"):
            with self.assertRaises(ValueError):
                official(url)
        self.assertEqual(encode_slope(np.array([-0.5, 0, 0.5])).tolist(), [0, 188, 255])
        with self.assertRaises(OSError):
            space(self.p.root, 2**70)

    def test_bad_inputs_and_recovery(self):
        folder = self.p.root / "raw"
        dest = folder / self.item["name"]
        folder.mkdir()
        dest.write_bytes(b"existing")
        with (
            patch("stillsea.assets.download.official", side_effect=lambda _: io.BytesIO(b"short")) as fetch,
            patch("stillsea.assets.download.time.sleep"),
        ):
            with self.assertRaisesRegex(ValueError, "Retry"):
                acquire(folder, [self.item], report=lambda _: None)
            self.assertEqual(fetch.call_count, 3)
        self.assertFalse(list(folder.glob("*.part")))
        self.assertEqual(dest.read_bytes(), b"existing")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            verify(dest, dict(bytes=8, sha256="0" * 64))
        with self.assertRaises(ValueError):
            acquire(folder, [self.item], self.p.input)
        self.assertEqual(dest.read_bytes(), b"existing")

    def test_version_and_texture_selection(self):
        for v in [{}, {"version": 1}, {"version": 2}]:
            self.assertEqual(selection(v), "standard")
        path = self.p.input / "project.json"
        for version in [1, 2]:
            write(path, dict(version=version, assets=dict(pack="astronomical", version="2")))
            with self.assertRaisesRegex(ValueError, "assets.version"):
                load(path)
        with self.assertRaisesRegex(ValueError, "textures"):
            selection(dict(assets=dict(pack="astronomical"), textures=dict(moon="local.png")))
        with self.assertRaisesRegex(ValueError, "assets install astronomical"):
            bind(self.p, dict(assets=dict(pack="astronomical")), self.p.input)
        with patch("stillsea.rendering.textures.textures") as convert:
            self.assertEqual(bind(self.p, dict(textures=dict(stars="stars.exr")), self.p.input), "custom")
            convert.assert_called_once()

    def test_writer_and_external_cli(self):
        cmd = [
            sys.executable,
            "-I",
            "-m",
            "stillsea",
            "assets",
            "status",
            "standard",
            "--workspace",
            self.p.root,
            "--json",
        ]
        with exclusive(self.p):
            result = subprocess.run(cmd, cwd=self.p.input, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"Active writer", result.stdout)
        subprocess.run(cmd, cwd=self.p.input, capture_output=True, check=True)

    def test_offline_regeneration(self):
        with patch("stillsea.assets.download.official", side_effect=AssertionError("Unexpected network")):
            c = Cache(self.p, "standard")
            self.assertTrue(c.build())
            old = sha(c.folder / "moon.bin")
            star = c.folder / "stars.bin"
            stamp = star.stat().st_mtime_ns
            self.assertFalse(c.build())
            with (c.folder / "moon.bin").open("r+b") as f:
                f.write(b"damage")
            self.assertFalse(c.status()["valid"])
            self.assertTrue(c.build())
            self.assertEqual(sha(c.folder / "moon.bin"), old)
            self.assertEqual(star.stat().st_mtime_ns, stamp)
            c.record.write_bytes(b"{")
            self.assertTrue(c.build())
            self.assertTrue(c.status()["valid"])
