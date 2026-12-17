import re
import struct
import subprocess
import unittest

import numpy as np

from stillsea.audio.envelope import music_envelope
from stillsea.audio.music import analyze
from stillsea.paths import SCENE, SHADERS, Paths, read
from stillsea.timeline.score import fade
from stillsea.timeline.timeline import BYTES, KEYS
from stillsea.typography.compose import select_face


class Protocol(unittest.TestCase):
    def test_packet(self):
        p = Paths()
        hlsl = (SHADERS / "Film.hlsl").read_text(encoding="utf8")
        scene = re.search(r"cbuffer Frame[^{]*\{\s*float4 ([^;]+);", hlsl).group(1)
        self.assertEqual(tuple(scene.split(",")), KEYS)
        post = (SHADERS / "postprocess/Finish.hlsl").read_text(encoding="utf8")
        self.assertRegex(post, r"float4 world;[^\n]*\n\s*float4 opacity\[3\];")
        layout = list(map(int, subprocess.check_output([p.exe, "--layout"]).split()))
        self.assertEqual(layout, [BYTES + struct.calcsize("<16f"), BYTES, struct.calcsize("<4f")])
        self.assertEqual(layout, [448, 384, 16])

    def test_controls(self):
        self.assertEqual([fade(x, 0, 2) for x in [-1, 0, 1, 2, 3]], [0, 0, 0.5, 1, 1])
        self.assertEqual(music_envelope(100, 48000, 0, 0), 1.0)
        self.assertEqual(read(SCENE / "analysis.json")["lookahead_ms"], [50, 250, 1000, 3000, 10000])
        self.assertEqual(select_face("roman", "A"), "roman")
        self.assertEqual(select_face("roman", "海"), "jp")

    def test_analyzer(self):
        t = np.arange(48000) / 24000
        x = (np.sin(440 * t * 2 * np.pi) * 0.2).astype("f")
        a, e = analyze(x)
        b, f = analyze(x)
        self.assertEqual(a.shape, (200, 3))
        np.testing.assert_array_equal(a, b)
        self.assertEqual(e, f)


if __name__ == "__main__":
    unittest.main()
