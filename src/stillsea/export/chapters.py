"""Align FFmpeg's QuickTime chapter track with its Nero chapter timestamps.
Only called on fresh, faststart, temporary files. Media payloads and offsets stay intact.
"""

import struct


def u(data, i):
    return struct.unpack_from(">I", data, i)[0]


def put(data, i, v):
    struct.pack_into(">I", data, i, v)


def boxes(data, start, end, key):
    while start < end:
        n = u(data, start)
        if not 8 <= n <= end - start:
            raise ValueError("invalid MP4 box")
        if data[start + 4 : start + 8] == key:
            yield start
        start += n


def child(m, i, key):
    return next(boxes(m, i + 8, i + u(m, i), key))


def align(path, delay):
    if delay <= 0:
        return
    with path.open("r+b") as f:
        h = f.read(8)
        while h[4:] != b"moov":
            n = u(h, 0)
            if n < 8 or h[4:] == b"mdat":
                raise ValueError("expected faststart")
            f.seek(n - 8, 1)
            h = f.read(8)
        offset = f.tell() - 8
        m = bytearray(h + f.read(u(h, 0) - 8))
        mv = child(m, 0, b"mvhd")
        assert m[mv + 8] == 0 and u(m, mv + 20) == 1000
        for tr in boxes(m, 8, len(m), b"trak"):
            md = child(m, tr, b"mdia")
            hd = child(m, md, b"hdlr")
            if m[hd + 16 : hd + 20] != b"text":
                continue
            th = child(m, tr, b"tkhd")
            ed = child(m, tr, b"edts")
            el = child(m, ed, b"elst")
            assert m[th + 8] == 0 and u(m, el) == 28 and u(m, el + 12) == 1 and u(m, el + 20) == 0
            assert hd > el and m[hd + 32 : hd + u(m, hd)] == b"SubtitleHandler\0"
            # movenc stores the leading delay inside sample 1, including when
            # mdhd and the edit duration already exclude that delay.
            mh = child(m, md, b"mdhd")
            st = child(m, child(m, child(m, md, b"minf"), b"stbl"), b"stts")
            assert m[mh + 8] == 0 and u(m, mh + 20) == 1000 and u(m, st + 16) == 1
            first = u(m, st + 20)
            assert first > delay
            put(m, st + 20, first - delay)
            span = sum(u(m, st + 16 + 8 * j) * u(m, st + 20 + 8 * j) for j in range(u(m, st + 12)))
            put(m, mh + 24, span)
            put(m, el + 16, span)
            put(m, th + 28, span + delay)
            put(m, ed, u(m, ed) + 12)
            put(m, el, 40)
            put(m, el + 12, 2)
            put(m, md, u(m, md) - 12)
            put(m, hd, u(m, hd) - 12)
            # Shorten the handler label, making room for a leading empty edit.
            m[hd + 32 : hd + 48] = b"Txt\0"
            m[el + 16 : el + 16] = struct.pack(">IiI", delay, -1, 65536)
            assert len(m) == u(h, 0)
            f.seek(offset)
            f.write(m)
            return
        raise ValueError("expected a chapter track")
