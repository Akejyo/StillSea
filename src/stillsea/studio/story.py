"""Review reels from absolute film packets, with one continuous audio encode."""

from stillsea import runtime
import copy
import math
import hashlib
import struct
import subprocess as sp
import wave
from uuid import uuid4
from ..inspection import sheet, summary
from ..paths import key, sha, write, ROOT, SHADERS, fingerprint
from ..preview import FPS, interval, plan, bounds, STEP
from ..export.pipeline import C, still, valid, render, mux, export
from ..export.verify import verify

WIDTH = 1920
PROFILE = "compat"


def intervals(info, music, req):
    mode = req.get("mode", "quick")
    if mode != "story":
        if "ranges" in req or "seconds" in req:
            raise ValueError("ranges and seconds require Story")
        items = [plan(info, mode, req.get("track"), req.get("start"), req.get("duration"))]
    else:
        if any(k in req for k in ("track", "start", "duration")):
            raise ValueError("Story uses ranges in absolute frames")
        first = bounds(info, info["rows"][0])[0] // STEP
        end = math.ceil(bounds(info, info["rows"][-1])[1] / STEP)
        budget = round(req.get("seconds", 30) * FPS)
        ranges = req.get("ranges")
        if ranges is not None:
            if "seconds" in req or not ranges or any(type(n) != int for pair in ranges for n in pair):
                raise ValueError("Supply nonempty frame pairs instead of seconds")
            merged = []
            for a, b in sorted(ranges):
                if not 0 <= a < b <= info["frames"]:
                    raise ValueError("Invalid frame range")
                if merged and a <= merged[-1][1]:
                    merged[-1][1] = max(b, merged[-1][1])
                else:
                    merged.append([a, b])
            items = [interval(info, a, b, "story", "locked film range") for a, b in merged]
        elif budget < 1:
            raise ValueError("Empty story")
        elif end - first <= budget:
            items = [interval(info, first, end, "story", "complete music span")]
        else:
            rows = music["rows"]
            # Reserve one original join and omit bins containing only a gap.
            count = min(5, max(1, budget // 48))
            items = []
            for i in range(count):
                size = (i + 1) * budget // count - i * budget // count
                lo = first + (end - first) * i // count
                hi = first + (end - first) * (i + 1) // count
                reason = "music sample"
                points = []
                for r in rows:
                    t = r["film"][0]
                    kind = "quiet" if i == 0 else "strong"
                    window = r["relative_windows"].get(kind)
                    x = t + (sum(window[:2]) / 2 if window else r["seconds"] / 2)
                    if r["film"][0] * FPS < hi and r["film"][1] * FPS > lo:
                        points.append(
                            (
                                abs(x * FPS - (lo + hi) / 2),
                                round(x * FPS),
                                kind if window else "track sample",
                            )
                        )
                if i == 0:
                    w = rows[0]["relative_windows"].get("quiet")
                    n = first + round((w[0] if w else 0) * FPS)
                    reason = "quiet" if w else "early music"
                elif i == count - 1:
                    n, reason = hi - size // 2, "last music"
                elif i == 1 and any(lo < r["film"][1] * FPS < hi for r in rows[:-1]):
                    edge = min(
                        (r for r in rows[:-1] if lo < r["film"][1] * FPS < hi),
                        key=lambda r: abs(r["film"][1] * FPS - (lo + hi) / 2),
                    )
                    n = round((edge["film"][1] + min(edge["gap"] / 2, size / FPS / 4)) * FPS)
                    reason = "original transition"
                elif points:
                    _, n, reason = min(points)
                else:
                    # A bin containing only a long gap is skipped.
                    continue
                a = max(lo, min(n - size // 2, hi - size))
                items.append(interval(info, a, a + size, "story", reason))
            if not items:
                items = [interval(info, first, first + budget, "story", "short music")]
    pos = 0
    for item in items:
        item["review"] = [pos, pos + item["frames"]]
        pos += item["frames"]
    if pos > 60 * FPS:
        raise ValueError("Review limit is 60 seconds. Select shorter excerpts")
    return items


def locate(result, seconds):
    frame = math.floor(seconds * FPS)
    for item in result["ranges"]:
        a, b = item["review"]
        if a <= frame < b:
            n = item["first"] + frame - a
            track = next((r for r in item["tracks"] if r["film"][0] <= n / FPS < r["film"][1]), None)
            return dict(
                review_frame=frame,
                film_frame=n,
                film_seconds=n / FPS,
                occurrence=track["occurrence"] if track else None,
                local=track["local"][0] + n / FPS - track["film"][0] if track else None,
            )
    raise ValueError("Outside review")


def board(s, pack, out, items, extra):
    picks = {round(min(s.start / 4, 8) * FPS): "opening" if s.start else "start"}
    for item in items:
        picks[(item["first"] + item["end"]) // 2] = item["reason"]
    for n in extra:
        picks[n] = "custom"
    picks[min(s.count - 1, round((s.last + min(8, s.cfg["outro"])) * FPS))] = "ending"
    images = []
    for n, reason in sorted(picks.items()):
        if type(n) != int or not 0 <= n < s.count:
            raise ValueError("Invalid board frame")
        name = out / f"frame-{n}.png"
        still(s, pack, WIDTH, PROFILE, n, name)
        track = next((r["id"] for r in s.q.rows if r["start"] <= n / FPS - s.start < r["end"]), "--")
        images.append((name, f"{track}    /    {n / FPS:.3f} s    /    {reason}"))
    sheet(images, out / "sheet.png")
    return [label for _, label in images]


def plate_hashes(pack):
    # Layer records have a 16-byte rectangle, RGBA8 and one group byte per pixel.
    result = []
    with pack.open("rb") as f:
        while header := f.read(16):
            _, _, w, h = struct.unpack("<4I", header)
            buf = f.read(w * h * 5)
            if len(buf) != w * h * 5:
                raise ValueError("Truncated typography layer")
            result.append(hashlib.sha256(header + buf).hexdigest())
    return result


def reel(s, pack, out, items):
    paths = s.paths
    folder = paths.cache / "reels"
    folder.mkdir(exist_ok=True)
    plates = plate_hashes(pack)
    identity = key(
        WIDTH,
        PROFILE,
        C["encoders"][PROFILE],
        sha(paths.exe),
        fingerprint(paths.tex, "*.bin"),
        fingerprint(paths.cso, "*.cso"),
        fingerprint(SHADERS, "*"),
        fingerprint(ROOT / "src/stillsea/export", "*.py"),
        sp.check_output([runtime.tool("ffmpeg"), "-version"]).splitlines()[0],
    )
    files = []
    view = copy.copy(s)
    view.paths = copy.copy(paths)
    view.paths.cache = out
    view.q = copy.copy(s.q)
    view.q.rows = []
    view.start = 0
    view.count = items[-1]["review"][1]
    view.review_counts = [item["frames"] for item in items]
    with wave.open(str(s.master())) as source, wave.open(str(out / "Master.wav"), "wb") as audio:
        audio.setparams(source.getparams())
        for i, item in enumerate(items):
            n, count = item["first"], item["frames"]
            frames = out / f"{i}.frames"
            s.packets(frames, n, count)
            digest = sha(frames)
            used = {int(packet[0]) for packet in struct.iter_unpack("<396xf48x", frames.read_bytes())}
            signature = key(identity, n, count, digest, [(i, plates[i]) for i in sorted(used)])
            file = folder / (signature + ".mp4")
            reuse = valid(file, signature, n, count, WIDTH, PROFILE)
            if not reuse:
                render(paths, "story-" + signature[:16], frames, pack, WIDTH, PROFILE, file)
                write(
                    file.with_suffix(".ok.json"),
                    dict(signature=signature, frame=n, count=count, hash=sha(file)),
                )
            item.update(reused=reuse, packets=digest, signature=signature)
            files.append(file)
            source.setpos(n * s.spf)
            data = source.readframes(count * s.spf)
            if len(data) != 4 * count * s.spf:
                raise ValueError("Incomplete master")
            audio.writeframes(data)
            a, b = item["review"]
            view.q.rows.append(dict(id=str(i + 1), title=f"Film frame {n}", start=a / FPS, end=b / FPS))
    mux(view, files, 0, view.count, out / "Story.mp4", WIDTH, PROFILE)
    return out / "Master.wav", 0


def review(v, s, pack, req, music):
    items = intervals(summary(s, WIDTH, PROFILE), music, req)
    count = items[-1]["review"][1]
    result = dict(revision=v.name, ranges=items, frames=count, profile=PROFILE, width=WIDTH)
    if req["operation"] == "plan":
        return result
    out = v / "reviews" / uuid4().hex
    out.mkdir(parents=True)
    mode = items[0]["mode"]
    if req.get("board", mode == "story") or req.get("board_only"):
        result["board"] = board(s, pack, out, items, req.get("points", []))
    if not req.get("board_only"):
        dest = out / (mode.title() + ".mp4")
        if mode == "story":
            master, start = reel(s, pack, out, items)
        else:
            item = items[0]
            start = item["first"]
            export(s, pack, v / "project.json", WIDTH, PROFILE, start, count, 60, dest, True, selected=item)
            master = s.paths.cache / "Master.wav"
            if "isolate" in item:
                master = master.parent / "isolated" / master.name
                start = 0
        result.update(
            video=dest.name, hash=sha(dest), verification=verify(dest, master, start, count, WIDTH, PROFILE)
        )
    result["review"] = out.name
    write(out / "result.json", result)
    return dict(directory=str(out), **result)


def compare(v, previous, prepare, req):
    out = v / "reviews" / uuid4().hex
    out.mkdir(parents=True)
    points = req["points"]
    if not points or len(points) > 24:
        raise ValueError("Choose 1 to 24 absolute comparison frames")
    results = []
    images = []
    for folder, label in [(previous, "Before"), (v, "After")]:
        s, pack = prepare(folder)
        states = []
        for n in points:
            if type(n) != int or not 0 <= n < s.count:
                raise ValueError("Frame outside comparison")
            path = out / f"{label}-{n}.png"
            still(s, pack, WIDTH, PROFILE, n, path)
            t = s.clocks(n)[1]
            state = s.q.director.state(t)
            level = state["aurora.intensity"]
            states.append(dict(frame=n, state=state, sha256=sha(path)))
            images.append((path, f"{label}    /    {n / FPS:.3f} s    /    aurora {level:.3f}"))
        results.append(dict(revision=folder.name, mix=sha(s.audio), plates=sha(pack), states=states))
    sheet(
        [im for pair in zip(images[: len(points)], images[len(points) :]) for im in pair], out / "sheet.png"
    )
    result = dict(review=out.name, versions=results)
    write(out / "result.json", result)
    return dict(directory=str(out), **result)
