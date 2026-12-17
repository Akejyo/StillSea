"""Opt-in asset integration. Supply an independent source directory or --online."""

import argparse
import tempfile
from pathlib import Path
from unittest.mock import patch

from stillsea.assets.cache import Cache
from stillsea.assets.download import acquire
from stillsea.paths import Paths, sha
from stillsea.progress import exclusive


def check(source):
    with tempfile.TemporaryDirectory(dir=Paths().root) as tmp:
        p = Paths(Path(tmp) / "月面 海 Test")
        with exclusive(p):
            c = Cache(p, "astronomical")
            items = c.info["files"]
            assert len(acquire(c.inputs, items, source)) == 3
            with patch(
                "stillsea.assets.download.official", side_effect=AssertionError("Unexpected download")
            ):
                assert not acquire(c.inputs, items)
                assert c.build() and c.status()["valid"]
                old = sha(c.folder / "moon.bin")
                assert not c.build()
                (c.folder / "moon.bin").write_bytes(b"short")
                assert not c.status()["valid"]
                assert c.build() and sha(c.folder / "moon.bin") == old
                if source:
                    f = c.inputs / items[0]["name"]
                    f.write_bytes(b"broken")
                    assert not c.status()["valid"]
                    assert acquire(c.inputs, items, source) == [items[0]["name"]]
                    assert c.status()["valid"]
                print("PASS astronomical", old)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--online", action="store_true")
    mode.add_argument("--from", dest="source", type=Path)
    check(parser.parse_args().source)
