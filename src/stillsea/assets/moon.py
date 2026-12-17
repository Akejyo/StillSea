"""SVS color and LOLA elevation to the existing RGBA8 sRGB shader contract."""

import numpy as np
from PIL import Image

SIZE = (4096, 2048)
DEM = (5760, 2880)
RADIUS_M = 1_737_400.0


def encode_slope(v):
    # The archival pack extends the power law through the sRGB toe.
    return np.rint(255 * np.clip(1.055 * np.maximum(0, 0.5 + v) ** (1 / 2.4) - 0.055, 0, 1))


def pack(color, elevation, report=print):
    width, height = SIZE
    with Image.open(color) as image:
        if (image.mode, image.size) != ("RGB", SIZE) or tuple(image.tag_v2[258]) != (16, 16, 16):
            raise ValueError("Expected 4K LROC RGB")
        # Pillow RGB TIFF decoding takes the most significant byte of each uint16.
        rgb = np.asarray(image)
    with Image.open(elevation) as image:
        if (image.mode, image.size) != ("I;16", DEM):
            raise ValueError("Expected unsigned 16-bit LOLA")
        raw = np.asarray(image)
    out = np.empty((height, width, 4), np.uint8)
    out[:, :, 3] = 255
    w, h = DEM
    pitch = 2 * np.pi * RADIUS_M / w
    x = ((np.arange(width)[None, :] + 0.5) * w / width).astype(int)

    def metres(y, x):
        # The unsigned TIFF reference sphere is 10 km below the LRO datum.
        return (raw[np.clip(y, 0, h - 1), x % w].astype(np.float64) - 20000) * 0.5

    for start in range(0, height, 128):
        block = slice(start, start + 128)
        y = ((np.arange(start, start + 128)[:, None] + 0.5) * h / height).astype(int)
        cosine = np.maximum(0.03, np.sin(np.pi * (y + 0.5) / h))
        east = (metres(y, x + 1) - metres(y, x - 1)) / (2 * pitch * cosine)
        north = (metres(y - 1, x) - metres(y + 1, x)) / (2 * pitch)
        r, g, b = rgb[block].astype(np.float64).transpose(2, 0, 1)
        # Keep the original binary64 operation order and truncate encoded luma.
        luma = 0.2126 * r + 0.7152 * g + 0.0722 * b
        out[block, :, 0] = luma.astype(np.uint8)
        out[block, :, 1] = encode_slope(east)
        out[block, :, 2] = encode_slope(north)
        if (start + 128) % 512 == 0:
            report(f"Moon {100 * (start + 128) // height}%")
    return out.tobytes()
