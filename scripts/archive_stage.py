"""Maintainer-only offline build. All inputs must be acquired and verified beforehand."""

from pathlib import Path, PureWindowsPath
import argparse
import hashlib
import json
import re
import struct
import sys
import subprocess as sp
import zipfile

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / "scripts/portable.lock.json").read_text(encoding="utf8"))
FILES = json.loads((ROOT / "scripts/source-files.json").read_text(encoding="utf8"))



def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def safe(name):
    p = PureWindowsPath(name)
    if (
        not name
        or "\\" in name
        or ":" in name
        or p.anchor
        or any(
            part in ("", ".", "..")
            or part.rstrip(" .") != part
            or re.fullmatch(r"(?i)(con|nul|prn|aux|com[0-9]|lpt[0-9])(\..*)?", part)
            for part in name.split("/")
        )
    ):
        raise ValueError("Unsafe release path: " + name)
    return name


def x64(data):
    if data[:2] != b"MZ" or len(data) < 64:
        raise ValueError("Missing PE header")
    offset = struct.unpack_from("<I", data, 60)[0]
    if data[offset : offset + 6] != b"PE\x00\x00\x64\x86":
        raise ValueError("Expected AMD64 image")


class Stage:
    def __init__(self, folder):
        self.root = folder
        folder.mkdir(parents=True)
        self.names = set()
        self.files = {}
        self.sizes = {}
        self.origins = {}

    def add(self, name, data, origin):
        safe(name)
        if name.casefold() in self.names:
            raise ValueError("Duplicate: " + name)
        if name.lower().endswith((".dll", ".pyd", ".exe")):
            x64(data)
        if name.lower().endswith(".cso") and not data.startswith(b"DXBC"):
            raise ValueError("Invalid shader " + name)
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            f.write(data)
        self.names.add(name.casefold())
        self.files[name] = sha(data)
        self.origins[name] = origin
        self.sizes[origin] = self.sizes.get(origin, 0) + len(data)
