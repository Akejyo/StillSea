"""Keep the galactic atlas at native resolution and in half-float light."""

import numpy as np

from stillsea.rendering.textures import convert


def pack(source, report=print):
    report("Decoding galactic EXR to half-float RGB")
    raw = convert("stars", source)
    if len(raw) != 4096 * 2048 * 8 or not np.isfinite(np.frombuffer(raw, "<f2")).all():
        raise ValueError("Invalid HDR payload")
    report("Stars 100%")
    return raw
