"""Anchor project assets to the checkout and caller inputs to the project file."""

import hashlib
import json
from pathlib import Path

from . import runtime

ROOT = runtime.ROOT
SCENE = ROOT / "scenes/moonlit-sea"
SHADERS = ROOT / ("bin/shaders" if runtime.PORTABLE else "shaders")


def read(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def write(p, x):
    tmp = p.with_suffix(".tmp.json")
    tmp.write_text(json.dumps(x, ensure_ascii=False, indent=2), encoding="utf8")
    tmp.replace(p)


def sha(p):
    with Path(p).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def key(*values):
    return hashlib.sha256(json.dumps(values, sort_keys=True, default=str).encode()).hexdigest()


def fingerprint(folder, pattern):
    return [
        (p.relative_to(folder).as_posix(), sha(p)) for p in sorted(folder.rglob(pattern)) if p.is_file()
    ]


class Paths:
    def __init__(self, workspace=None, create=True):
        self.root = runtime.workspace(workspace)
        layout = runtime.initialize(self.root)
        for name in ["cache", "build", "logs", "output", "input"]:
            p = self.root / name
            if create and not (layout and name == "build"):
                p.mkdir(exist_ok=True, parents=True)
            setattr(self, name, p)
        self.tex = self.cache / "textures"
        self.layers = self.cache / "layers"
        if layout:
            self.exe = ROOT / layout["renderer"]
            self.cso = ROOT / layout["shaders"]
            return
        self.exe = self.build / "bin/stillsea-render.exe"
        self.cso = (
            self.cache
            / "shaders"
            / key(
                fingerprint(SHADERS, "*"), fingerprint(ROOT / "native", "*"), sha(ROOT / "CMakeLists.txt")
            )[:20]
        )
        if create:
            self.cso.mkdir(parents=True, exist_ok=True)
