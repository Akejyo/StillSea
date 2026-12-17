"""Film inspection and proof sheets generated with the production renderer."""

import csv

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .configuration import presets
from .director import Director
from .export.encode import FPS
from .export.pipeline import still
from .paths import ROOT, read, write
from .rendering.build import build


def summary(s, w, p):
    q = s.q
    rows = [
        dict(
            instance=r.get("instance", r["id"]),
            number=r["id"],
            title=r["title"],
            file=r["source"],
            cover=r.get("cover"),
            start_sample=r["start_sample"],
            end_sample=r["end_sample"],
            film_start=s.start + r["start"],
            film_end=s.start + r["end"],
            decoded_samples=r["samples"],
            declared_samples=r.get("declared_samples"),
            gap=r["gap_samples"] / 48000,
            style=r.get("style"),
        )
        for r in q.rows
    ]
    cfg = q.info.get("controls", {})
    return dict(
        valid=True,
        tracks=len(rows),
        rows=rows,
        playlist_seconds=q.total,
        film_seconds=s.total,
        music_start=s.start,
        frames=s.count,
        output=[w, w * 9 // 16, FPS, p],
        scene=cfg.get("scene", "legacy"),
        keyframes=len(q.info.get("resolved", [])),
        resolved=q.info.get("resolved", []),
        settings=cfg,
        pages=s.cfg.get("pages") if s.cfg["typography"] else 0,
        asset_pack=s.paths.asset_pack,
        assets=[str(ROOT / "assets/fonts"), str(s.paths.tex), str(s.audio), *cfg.get("dependencies", [])],
    )


def sheet(images, output, cols=2):
    w, h = 640, 360
    canvas = Image.new("RGB", (w * cols, (h + 42) * ((len(images) + cols - 1) // cols)), "#080e18")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(str(ROOT / "assets/fonts/ebgaramond-EBGaramond.ttf"), 23)
    for i, (img, label) in enumerate(images):
        x, y = i % cols * w, i // cols * (h + 42)
        with Image.open(img) as im:
            canvas.paste(im.convert("RGB").resize((w, h), Image.Resampling.LANCZOS), (x, y))
        draw.text((x + 14, y + h + 6), label, font=font, fill="#c1d4df")
    canvas.save(output)


def dump_curves(s, path):
    q = s.q
    with path.open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "playlist_time",
                "rms",
                "bass",
                "flux",
                "intensity",
                "reflection",
                *[r["target"] for r in q.director.response.maps],
            ]
        )
        for i in range(int(q.total * 10)):
            t = i / 10
            y = q._sample(t, "features")
            v = q.director.state(t)
            writer.writerow(
                [
                    t,
                    y[0],
                    y[2],
                    y[5],
                    v["aurora.intensity"],
                    v["ocean.reflection_strength"],
                    *q.director.response.levels(t),
                ]
            )


def inspect(a, s, pack, w, p):
    q = s.q
    result = summary(s, w, p)
    if a.cmd == "validate":
        if getattr(a, "details", False):
            return result
        return {k: result[k] for k in ["valid", "tracks", "frames", "scene", "keyframes"]}
    if not 0 <= a.time < s.count / FPS:
        raise ValueError("time: outside film")
    idx = min(round(a.time * FPS), s.count - 1)
    t, song, world, sim = s.clocks(idx)
    result["clocks"] = dict(
        film=t, playlist=song, world=world, simulation=sim, typography=t, track=q.where(song)[1]
    )
    result["state"] = q.director.state(song) if hasattr(q, "director") else q.world.evaluate(song)
    result["packet"] = np.frombuffer(s.packet(idx), "<f4").tolist()
    if a.cmd == "inspect":
        if a.curves:
            if not hasattr(q, "director"):
                raise ValueError("--curves requires v2")
            a.curves.parent.mkdir(exist_ok=True, parents=True)
            dump_curves(s, a.curves)
        if a.output:
            a.output.parent.mkdir(parents=True, exist_ok=True)
            write(a.output, result)
        return result
    build(s.paths)
    dest = a.output or s.paths.output / a.cmd
    dest.mkdir(parents=True, exist_ok=True)
    images = []
    if a.cmd == "compare":
        if not hasattr(q, "director"):
            raise ValueError("compare requires v2")
        for name in presets()["scene"]:
            if name == "moonlit-sea":
                continue
            from .configuration import flat

            scene = read(ROOT / "presets/scenes" / (name + ".json"))
            settings = q.info["controls"]
            q.director = Director(
                q,
                {
                    **settings,
                    "base": flat(scene["scene"]),
                    "direction": dict(seed=settings["direction"]["seed"], keyframes=[]),
                },
            )
            img = dest / (name + ".png")
            still(s, pack, w, p, idx, img)
            images.append((img, name))
    else:
        times = sorted({0.0, q.total, *[k["seconds"] for k in q.info.get("resolved", [])]})
        if len(times) == 2:
            times = [q.total * i / 7 for i in range(8)]
        for i, at in enumerate(times):
            frame = min(s.count - 1, round((at + s.start) * FPS))
            img = dest / f"{i:03}.png"
            still(s, pack, w, p, frame, img)
            images.append((img, f"{100 * at / q.total:05.1f}%   /   {frame / FPS:.3f} s"))
    sheet(images, dest / "sheet.png")
    return dict(sheet=str(dest / "sheet.png"), images=[str(im) for im, _ in images])
