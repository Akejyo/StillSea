"""Pack materialization. The CLI holds the workspace writer lock for each operation."""

from stillsea import runtime
import subprocess
import sys
import time
from datetime import datetime, timezone

import numpy as np
import PIL

from stillsea.paths import key, read, sha, write
from stillsea.rendering import textures

from . import moon, stars
from .download import acquire
from .manifest import PACKS, manifest, selection
from .verification import good, space, verify

FIX = ("runtime/python.exe -I -B -X utf8" if runtime.PORTABLE else "python") + " -m stillsea assets install astronomical"


class Cache:
    def __init__(self, paths, pack, report=print):
        self.pack = pack
        self.info = manifest(pack)
        self.report = report
        self.root = paths.root / "assets"
        self.inputs = self.root / "downloads" / (pack + "-v1")
        deps = {
            "numpy": np.__version__,
            "Pillow": PIL.__version__,
            "python": sys.version.split()[0],
            "textures": sha(textures.__file__),
        }
        if pack == "astronomical":
            deps.update(
                moon=sha(moon.__file__),
                stars=sha(stars.__file__),
                ffmpeg=subprocess.check_output([runtime.tool("ffmpeg"), "-version"]).decode().splitlines()[0],
            )
        self.dependencies = deps
        self.id = key(self.info, deps)
        self.folder = self.root / "generated" / (pack + "-v1") / self.id
        self.record = self.folder / "provenance.json"

    def status(self):
        files = {i["name"]: good(self.inputs / i["name"], i) for i in self.info["files"]}
        outputs = {n: good(self.folder / (n + ".bin"), spec) for n, spec in self.info["outputs"].items()}
        try:
            rec = read(self.record)
            valid = (
                isinstance(rec, dict)
                and rec.get("key") == self.id
                and rec.get("dependencies") == self.dependencies
                and rec.get("manifest") == self.info
            )
        except (OSError, ValueError):
            valid = False
        return dict(
            pack=self.pack,
            version="1",
            directory=str(self.folder),
            sources=files,
            outputs=outputs,
            provenance=valid,
            valid=valid and all(outputs.values()) and all(files.values()),
        )

    def build(self, allow=True):
        state = self.status()
        if state["valid"]:
            self.report(f"{self.pack} verified cache hit")
            return False
        if not allow or not all(state["sources"].values()):
            raise ValueError(
                f"Missing or damaged {self.pack} assets. Run {FIX} in this workspace, or import originals and build."
            )
        self.folder.mkdir(parents=True, exist_ok=True)
        space(self.folder, sum(i["bytes"] for i in self.info["outputs"].values()))
        start = time.perf_counter()
        files = [self.inputs / i["name"] for i in self.info["files"]]
        for name, item in self.info["outputs"].items():
            if state["outputs"][name]:
                continue
            self.report(f"Generating {self.pack} {name}")
            if self.pack == "standard":
                data = textures.procedural(name)
            elif name == "moon":
                data = moon.pack(files[0], files[1], self.report)
            else:
                data = stars.pack(files[2], self.report)
            tmp = self.folder / (name + ".part")
            try:
                tmp.write_bytes(data)
                verify(tmp, item)
                tmp.replace(self.folder / (name + ".bin"))
            finally:
                tmp.unlink(missing_ok=True)
            del data
        write(
            self.record,
            dict(
                key=self.id,
                manifest=self.info,
                dependencies=self.dependencies,
                created=datetime.now(timezone.utc).isoformat(),
                seconds=time.perf_counter() - start,
            ),
        )
        return True


def bind(paths, spec, base):
    name = selection(spec)
    if name == "custom":
        # Preserve the original custom path, including a generated missing partner.
        paths.tex = paths.cache / "textures"
        textures.textures(paths, spec["textures"], base)
    else:
        cache = Cache(paths, name)
        cache.build(allow=name == "standard")
        paths.tex = cache.folder
    return name


def command(a, paths):
    if a.action == "list":
        return {name: manifest(name) for name in PACKS}
    if a.pack and a.name and a.pack != a.name:
        raise ValueError("Conflicting pack arguments")
    name = a.pack or a.name or "astronomical"
    cache = Cache(paths, name)
    if a.action == "inspect":
        return dict(
            manifest=cache.info,
            dependencies=cache.dependencies,
            key=cache.id,
            status=cache.status(),
            record=str(cache.record),
        )
    if (a.action == "import") != (a.source is not None):
        raise ValueError("Use assets import --from DIR for local inputs")
    if a.action == "import" and name == "standard":
        raise ValueError("Standard is generated locally")
    acquired = []
    if a.action in ("fetch", "import", "install") and cache.info["files"]:
        acquired = acquire(cache.inputs, cache.info["files"], a.source)
    built = cache.build() if a.action in ("build", "install") else False
    state = cache.status()
    if a.action in ("verify", "build", "install") and not state["valid"]:
        raise ValueError(f"Verification failed. Run python -m stillsea assets install {name}")
    return dict(**state, acquired=acquired, built=built)
