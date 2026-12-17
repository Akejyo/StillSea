import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from stillsea import runtime
from stillsea.paths import ROOT

spec = importlib.util.spec_from_file_location("release_tool", ROOT / "scripts/archive_stage.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class Portable(unittest.TestCase):
    def test_archive_paths_and_duplicates(self):
        for name in ["../data", "/test", "dir\\escape", "a//b", "aux.txt", "a:b", "dir./file", "a/../file"]:
            with self.assertRaises(ValueError):
                module.safe(name)
        with tempfile.TemporaryDirectory() as tmp:
            stage = module.Stage(Path(tmp) / "new")
            stage.add("x/海.txt", b"ok", "test")
            with self.assertRaises(ValueError):
                stage.add("X/海.txt", b"bad", "test")
            with self.assertRaises(ValueError):
                stage.add("bin/file.exe", b"not an image", "test")
            with self.assertRaises(ValueError):
                stage.add("bin/ps.cso", b"bad", "test")

    def test_workspace_priority(self):
        with (
            patch.object(runtime, "PORTABLE", True),
            patch.dict(runtime.os.environ, {"STILLSEA_WORKSPACE": str(ROOT / "workspace/example")}),
        ):
            self.assertEqual(runtime.workspace(), ROOT / "workspace/example")
            self.assertEqual(runtime.workspace(ROOT / "workspace/override"), ROOT / "workspace/override")
            with self.assertRaises(ValueError):
                runtime.workspace(ROOT / "runtime")

    def test_missing_main10(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(
                runtime,
                "verify_package",
                return_value={"renderer": "unavailable", "external": {"ffmpeg": {"version": "version"}}},
            ),
            patch.object(runtime, "MEDIA", {"ffmpeg": "fixture"}),
            patch.object(runtime.sp, "run") as invoke,
            patch.object(runtime.sp, "check_output", return_value=b" exr "),
        ):

            def fake(args, **kwargs):
                return runtime.sp.CompletedProcess(args, int("hevc_nvenc" in args), b"version", b"")

            invoke.side_effect = fake
            with patch("psutil.Process") as process:
                process.return_value.memory_maps.return_value = []
                flags = runtime.report(Path(tmp))["flags"]
            self.assertFalse(flags["Main10"])
            self.assertTrue(flags["preview"])

    def test_no_compiler_fallback(self):
        from stillsea.rendering import build

        with patch.object(runtime, "PORTABLE", True), patch.object(build, "toolchain") as compiler:
            with self.assertRaises(RuntimeError):
                build.build(None, force=True)
            compiler.assert_not_called()

    def test_locked_inputs_and_skill(self):
        self.assertEqual(len(module.LOCK["inputs"]), 6)
        self.assertEqual(len(module.FILES), len({n.casefold() for n in module.FILES}))
        self.assertIn(".agents/skills/stillsea/SKILL.md", module.FILES)
        for name in module.FILES:
            module.safe(name)
