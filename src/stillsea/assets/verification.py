"""Verify exact download and texture bytes before accepting a cache entry."""

import shutil

from PIL import Image

from stillsea.paths import sha


def verify(path, item):
    if not path.is_file() or path.stat().st_size != item["bytes"]:
        raise ValueError(f"Missing or wrong size: {path}")
    if sha(path) != item["sha256"]:
        raise ValueError(f"SHA-256 mismatch: {path}")
    if "url" not in item:
        return
    if item["format"] == "RGB HALF EXR":
        with path.open("rb") as f:
            if f.read(4) != b"v/1\x01":
                raise ValueError(f"Invalid OpenEXR: {path}")
    else:
        with Image.open(path) as im:
            mode = "RGB" if item["format"] == "RGB16 sRGB TIFF" else "I;16"
            if (
                im.format != "TIFF"
                or list(im.size) != item["size"]
                or im.mode != mode
                or tuple(im.tag_v2[258]) != ((16, 16, 16) if mode == "RGB" else (16,))
            ):
                raise ValueError(f"Invalid TIFF: {path}")
            im.verify()


def good(path, item):
    try:
        verify(path, item)
        return True
    except (ValueError, OSError):
        return False


def space(folder, need):
    if shutil.disk_usage(folder).free < need + 16 * 1024**2:
        raise OSError(f"Insufficient workspace space for {need} bytes plus 16 MiB reserve")
