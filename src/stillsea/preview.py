"""Plan half-open preview intervals using the prepared PCM timeline."""

from math import ceil, isfinite

FPS = 24
RATE = 48000
STEP = RATE // FPS


def select(rows, selector):
    if not rows:
        raise ValueError("Empty playlist")
    text = str(selector).strip()
    if text.startswith("id:"):
        found = [i for i, r in enumerate(rows) if r.get("instance") == text[3:]]
    elif text.lstrip("#").isdecimal():
        found = [int(text.removeprefix("#")) - 1]
    else:
        found = [i for i, r in enumerate(rows) if r.get("instance") == text]
        if not found and text:
            found = [i for i, r in enumerate(rows) if r.get("title") == text]
    if len(found) != 1 or not 0 <= found[0] < len(rows):
        raise ValueError("Track missing or ambiguous. Use #number or id:occurrence")
    return found[0]


def bounds(info, row):
    if "start_sample" in row and "music_start" in info:
        origin = round(info["music_start"] * RATE)
        return origin + row["start_sample"], origin + row["end_sample"]
    return tuple(round(row[k] * RATE) for k in ("film_start", "film_end"))


def interval(info, first, end, mode, reason):
    if not 0 <= first < end <= info["frames"]:
        raise ValueError("Invalid film interval")
    music = round(info.get("music_start", info["rows"][0]["film_start"]) * RATE)
    parts = []
    total = 0
    for idx, r in enumerate(info["rows"], 1):
        a, b = bounds(info, r)
        x, y = max(first * STEP, a), min(end * STEP, b)
        if y <= x:
            continue
        total += y - x
        parts.append(
            dict(
                number=idx,
                occurrence=r.get("instance", str(idx)),
                film=[x / RATE, y / RATE],
                local=[(x - a) / RATE, (y - a) / RATE],
            )
        )
    return dict(
        mode=mode,
        first=first,
        end=end,
        frames=end - first,
        film=[first / FPS, end / FPS],
        playlist=[(first * STEP - music) / RATE, (end * STEP - music) / RATE],
        tracks=parts,
        reason=reason,
        warnings=[],
        music_seconds=total / RATE,
    )


def plan(info, mode="quick", track=None, start=None, duration=None):
    rows = info["rows"]
    if not rows:
        raise ValueError("Empty playlist")
    if mode == "absolute":
        if track is not None:
            raise ValueError("Absolute time cannot select a track")
        if (
            start is None
            or duration is None
            or not isfinite(start)
            or not isfinite(duration)
            or duration <= 0
        ):
            raise ValueError("Invalid start/duration")
        n = round(start * FPS)
        return interval(info, n, min(info["frames"], n + round(duration * FPS)), mode, "explicit film time")
    if start is not None or duration is not None:
        raise ValueError("Do not combine --mode with --start or --duration")
    if mode not in ("quick", "track", "still") or (track is not None) != (mode == "track"):
        raise ValueError("Use --mode track --track ID or --mode quick without a track")
    i = select(rows, track) if mode == "track" else 0
    a, b = bounds(info, rows[i])
    first = (a + STEP - 1) // STEP
    limit = b // STEP
    if b <= a:
        raise ValueError("Empty track")
    if mode == "still":
        n = round(a / STEP) + min(288, max(0, (ceil(b / STEP) - round(a / STEP) - 1) // 2))
        return interval(info, n, n + 1, mode, "still inside first track")
    if mode == "quick":
        first += min(72, max(0, (ceil(b / STEP) - first - 360) // 2))
        end = min(first + 360, ceil(bounds(info, rows[-1])[1] / STEP))
        reason = (
            "keep original music offset"
            if b - a >= 15 * RATE
            else "continuous from music start through real gaps"
        )
    else:
        # Contain every full frame in the occurrence. A subframe item gets one
        # intersecting picture, with audio explicitly restricted to this occurrence.
        end = min(limit, first + 360)
        if end <= first:
            first = min(first, (b - 1) // STEP)
            end = first + 1
        reason = "only this occurrence, whole frames inside its PCM bounds"
    result = interval(info, first, end, mode, reason)
    if mode == "track":
        result["occurrence"] = rows[i].get("instance", str(i + 1))
        if a % STEP or b % STEP:
            result["warnings"].append("inward_frame_rounding")
        if first * STEP < a or end * STEP > b:
            result.update(
                isolate=[i, a, b], reason="subframe occurrence, one intersecting picture and isolated PCM"
            )
            result["tracks"] = [r for r in result["tracks"] if r["number"] == i + 1]
            result["music_seconds"] = (min(b, end * STEP) - max(a, first * STEP)) / RATE
            result["warnings"] = ["subframe"]
    elif 2 * result["music_seconds"] < result["frames"] / FPS:
        result["warnings"].append("long_gap")
    return result


def selection(info, still=False, custom=None):
    if custom is None:
        return plan(info, "still" if still else "quick")
    if not still and str(custom).lower().startswith("t "):
        return plan(info, "track", str(custom)[2:].strip())
    return plan(info, "absolute", start=float(custom), duration=1 / FPS if still else 15)


def isolate(score, selected):
    # Used only when there is no complete video frame inside the occurrence.
    # The public master and absolute video packets never change.
    import copy
    import wave

    idx, a, b = selected["isolate"]
    offset = selected["first"] * STEP
    row = score.q.rows[idx]
    view = copy.copy(score)
    view.q = copy.copy(score.q)
    view.q.rows = [dict(row, start=0, end=1 / FPS)]
    view.start = 0
    view.count = 1
    view.paths = copy.copy(score.paths)
    view.paths.cache = score.paths.cache / "isolated"
    view.paths.cache.mkdir(exist_ok=True)
    with wave.open(str(score.audio)) as src, wave.open(str(view.paths.cache / "Master.wav"), "wb") as dst:
        dst.setparams(src.getparams())
        skip = max(0, a - offset)
        src.setpos(max(a, offset) - round(score.start * RATE))
        data = bytes(4 * skip) + src.readframes(min(b, offset + STEP) - max(a, offset))
        dst.writeframes(data.ljust(STEP * 4, b"\0"))
    return view
