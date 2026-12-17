"""Offline launcher checks. No compiler, installer, network, or driver changes."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from stillsea.paths import Paths, read
from stillsea.project import load
from stillsea.wizard import host
from stillsea.wizard.__main__ import available
from stillsea.wizard.create import absolute_paths, demo, input_paths, order, sample


class Wizard(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name) / "星の海 & Ocean !"
        self.base.mkdir()

    def test_paths_and_order(self):
        tracks = [self.base / "夜 2.wav", self.base / "10 $.ogg"]
        self.assertEqual(input_paths(" ".join(f'"{p}"' for p in tracks)), tracks)
        self.assertEqual(order(tracks, "2，1"), tracks[::-1])
        for bad in ("1 1", "2 3", "0 1", "1"):
            with self.assertRaises(ValueError):
                order(tracks, bad)

    def test_music_window(self):
        info = {"frames": 2400, "rows": [{"film_start": 40, "film_end": 70}]}
        self.assertEqual(sample(info), (43, 15))
        self.assertEqual(sample(info, True)[0], 52)
        info["rows"][0]["film_end"] = 40.25
        self.assertEqual(sample(info), (40, 0.25))
        self.assertEqual(sample(info, False, "99"), (99, 1))
        with self.assertRaises(ValueError):
            sample(info, False, "100")

    def test_no_overwrite(self):
        f = self.base / "Film.mp4"
        f.touch()
        f.with_name("Film-2.partial.mp4").touch()
        self.assertEqual(available(f).name, "Film-3.mp4")
        paths = Paths(self.base)
        a = demo(paths)
        self.assertEqual(demo(paths), a)
        self.assertEqual(load(a)["artist"], "")
        self.assertEqual(read(a)["music_response"], "subtle")
        a.write_text("user edits")
        self.assertNotEqual(demo(paths), a)
        self.assertEqual(a.read_text(), "user edits")

    def test_preserve_references(self):
        p = {
            "playlist": "./list.json",
            "scene": {"textures": {"moon": "moon.png"}},
            "direction": "./cue.json",
            "output": {"segment_seconds": 30},
        }
        moved = absolute_paths(p, self.base)
        self.assertEqual(moved["playlist"], str(self.base / "list.json"))
        self.assertEqual(moved["direction"], str(self.base / "cue.json"))
        self.assertEqual(moved["scene"]["textures"]["moon"], str(self.base / "moon.png"))
        self.assertEqual(moved["output"]["segment_seconds"], 30)

    def test_read_only_and_full(self):
        with patch.object(host.tempfile, "TemporaryFile", side_effect=PermissionError):
            self.assertEqual(host.can_write(self.base), "permission")
        with patch.object(host.shutil, "disk_usage") as disk:
            disk.return_value.free = 0
            self.assertEqual(host.can_write(self.base, 1), "space")

    def test_diagnostics(self):
        def fake(args, *a, **kw):
            if "hevc_nvenc" in args or args[0] == "nvidia-smi":
                return ""
            return "OK"

        exe = self.base / "device"
        exe.touch()
        with (
            patch.object(host, "WS", self.base),
            patch.object(host, "probe", side_effect=fake),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            ui = host.Console()
            result = host.check(ui, exe)
            public = ui.log.with_suffix(".share.json").read_text()
        self.assertTrue(result["h264_nvenc high"])
        self.assertFalse(result["hevc_nvenc main10"])
        self.assertTrue(result["PNG / D3D11 + media"])
        self.assertTrue(all(x in [True, False, None] for x in json.loads(public).values()))
        self.assertNotIn(str(self.base), public)

    def test_damaged_env(self):
        v = self.base / ".venv/Scripts/python.exe"
        v.parent.mkdir(parents=True)
        v.write_bytes(b"wrong")
        with patch.object(host, "ROOT", self.base), patch.object(host, "probe", return_value=""):
            path, state = host.find_env()
        self.assertNotEqual(path, v.parents[1])
        self.assertFalse(state)
        self.assertEqual(v.read_bytes(), b"wrong")

    def test_cancel_and_retry(self):
        with patch.object(host, "WS", self.base), patch("builtins.input", return_value="/b"):
            with self.assertRaises(host.Back):
                host.Console().ask("source")
        with (
            patch.object(host, "WS", self.base),
            patch.object(host, "bootstrap", side_effect=[host.Failure("piphelp"), 0]),
            patch.object(host.sys.stdin, "isatty", return_value=True),
            patch("builtins.input", return_value="r"),
            patch.object(host.sys, "argv", ["host.py"]),
        ):
            self.assertEqual(host.main(), 0)
        # A batch caller cannot answer a retry prompt.
        with (
            patch.object(host, "WS", self.base),
            patch.object(host, "bootstrap", side_effect=host.Failure("piphelp")),
            patch.object(host.sys.stdin, "isatty", return_value=False),
            patch("builtins.input") as prompt,
            patch.object(host.sys, "argv", ["host.py"]),
        ):
            self.assertEqual(host.main(), 2)
            prompt.assert_not_called()

    def test_no_implicit_download(self):
        with patch.object(host, "WS", self.base), patch.object(host.Console, "run") as run:
            with self.assertRaises(host.Failure):
                host.install(host.Console(), self.base / ".venv", self.base / "empty")
            run.assert_not_called()

    def test_edited_split_keeps_references(self):
        from stillsea.wizard.create import configure

        f = self.base / "song.wav"
        f.touch()
        section = self.base / "type.json"
        section.write_text('{"enabled":false,"credit":"Studio"}')
        source = self.base / "project.json"
        source.write_text('{"version":2,"tracks":[{"file":"song.wav"}],"typography":"type.json"}')
        with patch.object(host, "WS", self.base), patch("builtins.input", return_value=""):
            new = configure(host.Console(), Paths(self.base), source)
        self.assertEqual(load(new), load(source))
        self.assertNotEqual(new, source)
