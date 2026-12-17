"""Content-addressed audio preparation for version 2."""

from stillsea import runtime
import hashlib
import io
import json
import subprocess as sp
import wave
from fractions import Fraction
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps

from stillsea.paths import SCENE, fingerprint, key, read, sha, write

from .envelope import RATE
from .features import features
from .mixing import build_mix


def cached(files, stamp, make):
    def identity():
        return [sha(f) for f in files]

    try:
        if read(stamp) == identity():
            return True
    except (ValueError, OSError):
        pass
    stamp.unlink(missing_ok=True)
    make()
    write(stamp, identity())
    return False


def probe(f):
    data = json.loads(
        sp.check_output([runtime.tool("ffprobe"), "-v", "error", "-show_format", "-show_streams", "-of", "json", f])
    )
    stream = next((s for s in data["streams"] if s["codec_type"] == "audio"), None)
    if not stream:
        raise ValueError("no audio stream")
    tags = {
        k.lower(): str(v).replace("\n", " ").replace("\r", " ").strip()
        for part in (data["format"], stream)
        for k, v in part.get("tags", {}).items()
    }
    picture = next(
        (s["index"] for s in data["streams"] if s.get("disposition", {}).get("attached_pic")), None
    )
    return stream, tags, picture


def cover(folder, f, explicit, picture, stem):
    def choices():
        if explicit:
            yield explicit
        if picture is not None:
            try:
                yield io.BytesIO(
                    sp.check_output(
                        [
                            runtime.tool("ffmpeg"),
                            "-v",
                            "error",
                            "-nostdin",
                            "-i",
                            f,
                            "-map",
                            f"0:{picture}",
                            "-frames:v",
                            "1",
                            "-c:v",
                            "png",
                            "-f",
                            "image2pipe",
                            "-",
                        ]
                    )
                )
            except sp.CalledProcessError:
                pass
        for p in sorted(f.parent.iterdir()):
            if p.stem.lower() in ("cover", "folder", "front", "album") and p.suffix.lower() in (
                ".jpg",
                ".jpeg",
                ".png",
                ".webp",
            ):
                yield p

    for src in choices():
        try:
            with Image.open(src) as pic:
                im = ImageOps.exif_transpose(pic).convert("RGB")
                n = min(*im.size, 1440)
                im = ImageOps.fit(im, (n, n), method=Image.Resampling.LANCZOS)
            break
        except (ValueError, OSError, Image.DecompressionBombError):
            continue
    else:
        im = Image.new("RGB", (720, 720), "#101929")
        draw = ImageDraw.Draw(im)
        draw.ellipse((188, 164, 532, 508), fill=(80 + int(stem[:2], 16) // 2, 174, 195))
        draw.rectangle((0, 391, 720, 720), fill="#193147")
    path = folder / ("art-" + key(im.size, hashlib.sha256(im.tobytes()).hexdigest()) + ".png")
    im.save(path, compress_level=2)
    return str(path)


def packet_end(path, stream):
    """Recognize only unambiguous AAC-LC priming plus a partial last access unit."""
    rate = int(stream["sample_rate"])
    if (
        stream.get("codec_name") != "aac"
        or stream.get("profile") != "LC"
        or stream.get("time_base") != f"1/{rate}"
        or stream.get("start_pts") != 0
    ):
        return None
    rows = json.loads(
        sp.check_output(
            [
                runtime.tool("ffprobe"),
                "-v",
                "error",
                "-select_streams",
                "a:0",
                "-show_entries",
                "packet=pts,duration:packet_side_data=skip_samples,discard_padding",
                "-of",
                "json",
                path,
            ]
        )
    )["packets"]
    if (
        len(rows) < 3
        or rows[0].get("pts") != -1024
        or not any(v.get("skip_samples") == 1024 for v in rows[0].get("side_data_list", []))
    ):
        return None
    for i, row in enumerate(rows[1:]):
        if row.get("pts") != 1024 * i or (i < len(rows) - 2 and row.get("duration") != 1024):
            return None
        if any(
            v.get("discard_padding", 0) or v.get("skip_samples", 0) for v in row.get("side_data_list", [])
        ):
            return None
    last = rows[-1]
    if 0 < last.get("duration", 0) < 1024 and last["pts"] + last["duration"] == stream.get("duration_ts"):
        return stream["duration_ts"]
    return None


def analyze(f, folder, version, cfg, timing="decoded"):
    stream, tags, picture = probe(f)
    end = packet_end(f, stream) if f.suffix.lower() == ".m4a" and timing == "packet" else None
    stem = key(sha(f), version, end)
    wav, raw, analysis = [folder / (stem + ext) for ext in (".wav", ".raw", ".npz")]

    def decode():
        for target, args in [(wav, ["-c:a", "pcm_s16le"]), (raw, ["-f", "f32le"])]:
            tmp = target.with_stem(stem + ".work")
            sp.run(
                [
                    runtime.tool("ffmpeg"),
                    "-nostdin",
                    "-v",
                    "error",
                    "-xerror",
                    "-y",
                    "-i",
                    f,
                    "-map",
                    "0:a:0",
                    "-vn",
                    *([] if end is None else ["-af", f"atrim=end_sample={end}"]),
                    "-ar",
                    "48000",
                    "-ac",
                    "2",
                    *args,
                    tmp,
                ],
                check=True,
            )
            tmp.replace(target)

    reused = cached([wav, raw], folder / (stem + ".pcm.json"), decode)
    with wave.open(str(wav)) as w:
        count = w.getnframes()
    if count < 48 or count * 8 != raw.stat().st_size:
        raise ValueError("expected matching PCM streams of at least 1 ms")

    def compute():
        data = features(wav)
        n = len(data["curves"])
        data["future"] = np.minimum(
            np.arange(n, dtype="i")[:, None] + np.rint(np.array(cfg["lookahead_ms"]) * 0.1).astype("i"),
            n - 1,
        )
        tmp = analysis.with_suffix(".part.npz")
        np.savez_compressed(tmp, **data)
        tmp.replace(analysis)

    hit = cached([analysis], folder / (stem + ".analysis.json"), compute)
    declared = (
        round(int(stream["duration_ts"]) * Fraction(stream["time_base"]) * RATE)
        if "duration_ts" in stream
        else None
    )
    return (
        dict(
            key=stem,
            samples=count,
            seconds=count / RATE,
            raw=str(raw),
            wav=str(wav),
            analysis=analysis.name,
            declared_samples=declared,
            packet_end=end,
        ),
        tags,
        picture,
        reused and hit,
    )


def fades(r, spec, length, at):
    names = ("fade_in", "fade_out")
    fixed = sum(r.get(k, 0) for k in names)
    if fixed > length + 1e-10:
        raise ValueError(at + ".fade_in/fade_out exceeds decoded length")
    automatic = sum(spec[k] for k in names if k not in r)
    scale = min(1.0, max(0.0, length - fixed) / automatic) if automatic else 1.0
    return [r.get(k, spec[k] * scale) for k in names]


def playlist(spec, base, cache):
    cfg = read(SCENE / "analysis.json")
    version = key(
        cfg,
        fingerprint(Path(__file__).parent, "*.py"),
        np.__version__,
        sp.check_output([runtime.tool("ffmpeg"), "-version"]).decode().splitlines()[0],
    )
    seen, images, rows, gaps = {}, {}, [], []
    start = 0
    tracks = spec["tracks"]
    for i, r in enumerate(tracks):
        at = f"tracks[{i}]"
        f = Path(r["file"])
        try:
            if f not in seen:
                seen[f] = analyze(f, cache, version, cfg, spec["m4a_timing"])
        except (ValueError, OSError, sp.CalledProcessError, wave.Error) as e:
            raise ValueError(f"{at}.file: {f}: {e}") from e
        data, tags, pic, hit = seen[f]
        row = dict(
            data, id=f"{i + 1:02}", instance=r["id"], style=r["style"], source=str(f), gain_db=r["gain_db"]
        )
        for k in ("title", "artist", "album"):
            row[k] = r.get(k, tags.get(k) or (f.stem if k == "title" else ""))
        img = base / r["cover"] if r.get("cover") else None
        if spec["typography"]:
            if (f, img) not in images:
                images[f, img] = cover(cache, f, img, pic, row["key"])
            row["cover"] = images[f, img]
        end = start + row["samples"]
        gap = round(r.get("gap", spec["gap"]) * RATE) if i + 1 < len(tracks) else 0
        if i + 1 < len(tracks):
            gaps.append(
                dict(
                    id=str(i),
                    start_sample=end,
                    end_sample=end + gap,
                    start=end / RATE,
                    end=(end + gap) / RATE,
                    center=(end + gap * 0.5) / RATE,
                    seconds=gap / RATE,
                )
            )
        a, b = fades(r, spec, row["seconds"], at)
        row.update(
            start_sample=start,
            end_sample=end,
            start=start / RATE,
            end=end / RATE,
            gap_samples=gap,
            fade_in=a,
            fade_out=b,
        )
        if data["declared_samples"] is not None and abs(row["samples"] - data["declared_samples"]) > 1:
            print(
                at,
                "decoded minus container samples:",
                row["samples"] - data["declared_samples"],
                "(PCM retained)",
            )
        rows.append(row)
        start = end + gap
        print("Audio", i + 1, "/", len(tracks), row["title"][:72], "cached" if hit else "ready", flush=True)
        if start + spec["_padding"] * RATE + 1999 > (2**32 - 37) // 4:
            raise ValueError(at + ": combined film exceeds RIFF 4 GiB limit")
    settings = dict(trim_db=spec["trim_db"])
    mix = cache / (
        "mix-"
        + key(
            settings,
            [[r[k] for k in ("key", "gap_samples", "fade_in", "fade_out", "gain_db")] for r in rows],
        )
        + ".wav"
    )
    cached([mix], mix.with_suffix(".json"), lambda: build_mix(mix, rows, settings))
    info = dict(
        rows=rows,
        gaps=gaps,
        total=start / RATE,
        settings=cfg,
        mix=mix.name,
        version=version,
        v2=True,
        transition=spec["transition"],
    )
    write(cache / "index.json", info)
    return info
