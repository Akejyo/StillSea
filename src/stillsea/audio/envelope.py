import numpy as np

RATE = 48000


def smooth(x):
    v = np.clip(x, 0.0, 1.0)
    return v * v * (3 - 2 * v)


def music_envelope(pos, count, fade_in, fade_out):
    gain = 1.0
    if fade_in > 0:
        gain = smooth(pos / max(1, round(fade_in * RATE)))
    if fade_out > 0:
        gain = gain * smooth((count - 1 - pos) / max(1, round(fade_out * RATE)))
    return gain
