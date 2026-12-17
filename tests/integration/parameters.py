"""Evaluate structured state, binary packet and observed YUV effects on D3D11."""

import hashlib
import subprocess as sp

import numpy as np

from stillsea.export.encode import command
from stillsea.export.pipeline import setup
from stillsea.parameters import REG
from stillsea.paths import SHADERS, Paths, write


def run(main):
    dest = main.root / "checks/Parameters"
    dest.mkdir(exist_ok=True, parents=True)
    p = Paths(dest / "bench")
    p.exe = main.exe
    p.cso = main.cso
    source = main.input / "minimal"
    f = p.input / "controls.json"
    write(
        f,
        dict(
            version=2,
            tracks=[dict(file=str(source / "Tides.wav"))],
            style="emerald-aurora",
            music_response=dict(strength=1, mappings=[]),
        ),
    )
    s, pack = setup(p, f, 1920)
    d = s.q.director
    assert s.q.events[0]
    rows = []
    batches = []
    for name, r in REG.items():
        times = [12.0, 23.0] if name.endswith("speed") else [12.0]
        if name == "ocean.music":
            times = [3.0, 12.0]
        for t in times:
            d.direction.base.clear()
            if name in ("atmosphere.warmth", "atmosphere.fog", "post.highlights"):
                d.direction.base.update({"atmosphere.sunrise": 0.48, "atmosphere.dawn": 0.22})
            if name == "aurora.drift_speed":
                d.direction.base["aurora.fragmentation"] = 0.7
            if name == "ocean.moon_reflection":
                d.direction.base.update({"moon.brightness": 2, "moon.elevation": 9, "aurora.intensity": 0})
            if r["type"] == "color":
                levels = [[0.24, 0.35, 0.66], r["default"], [1.85, 1.33, 0.91]]
            else:
                levels = [r["minimum"], r["default"], r["maximum"]]
            if name == "aurora.orientation":
                levels = [-45, 0, 45]
            count = round(t * 24)
            packets = []
            states = []
            for x in levels:
                d.direction.base[name] = x
                states.append(d.state(t)[name])
                packets.append(s.packet(count))
            assert states == levels and all(len(k) == 448 for k in packets)
            row = dict(
                name=name,
                time=t,
                state=True,
                packet=packets[0] != packets[2],
                levels=levels,
                packet_hashes=[hashlib.sha256(v).hexdigest() for v in packets],
            )
            rows.append(row)
            batches.extend(packets)
    packets = dest / "controls.frames"
    packets.write_bytes(b"".join(batches))
    cmd = command(p, packets, pack, 1920, 10)
    size = 1920 * 1080 * 3
    import os

    log = dest / "readback.log"
    with (
        log.open("wb") as audit,
        sp.Popen(
            cmd,
            cwd=SHADERS,
            stdout=sp.PIPE,
            stderr=audit,
            env=dict(os.environ, STILLSEA_VERIFY_CONSTANTS="1"),
        ) as child,
    ):
        for row in rows:
            data = child.stdout.read(size * 3)
            if len(data) != size * 3:
                raise RuntimeError("Short output")
            a, b, c = (np.frombuffer(data, "<u2").reshape(3, -1) >> 6).astype("i2")
            row["changed"] = int(np.count_nonzero(a != c))
            row["mae"] = float(np.abs(a - c).mean())
            row["from_default"] = [int(np.count_nonzero(a != b)), int(np.count_nonzero(c != b))]
            row["visual"] = row["changed"] > 0
        assert child.wait() == 0
    assert f"D3D constants verified {len(batches)}" in log.read_text()
    for r in rows:
        r["gpu_readback"] = True
    # Random access versus one-shot delivery, including a reorder and a part boundary.
    packets.write_bytes(b"".join([s.packet(n) for n in [239, 240, 241, 240]]))
    out = sp.check_output(cmd, cwd=SHADERS)
    packets.write_bytes(s.packet(240))
    assert out[size : 2 * size] == out[-size:] == sp.check_output(cmd, cwd=SHADERS)
    write(dest / "matrix.json", rows)
    print(
        "Tested",
        len(REG),
        "parameters",
        len(rows),
        "triplets. No effect:",
        [r["name"] for r in rows if not r["visual"] or not r["packet"]],
    )
    for r in rows:
        if not r["visual"]:
            print(r)
    assert all(r["packet"] and r["visual"] for r in rows)


if __name__ == "__main__":
    run(Paths())
