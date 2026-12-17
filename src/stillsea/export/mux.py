from stillsea import runtime
from .chapters import align
from .encode import FPS, C, probe, sp, verify_video, write


def mux(score, files, start, count, dest, width, profile):
    cmd = [runtime.tool("ffmpeg"), "-v", "error", "-nostdin", "-y"]
    tmp = dest.with_suffix(".partial.mp4")
    if len(files) == 1:
        cmd += ["-i", str(files[0])]
    else:
        concat = score.paths.cache / "sequence.ffconcat"
        lines = ["ffconcat version 1.0"]
        lengths = getattr(score, "review_counts", None)
        elapsed = 0
        for i, file in enumerate(files):
            lines.append("file '" + file.resolve().as_posix().replace("'", "'\\''") + "'")
            if lengths is not None:
                # MP4 container durations round to milliseconds. Difference
                # cumulative microsecond timestamps to avoid accumulating drift.
                before = round(elapsed * 1_000_000 / FPS)
                elapsed += lengths[i]
                micros = round(elapsed * 1_000_000 / FPS) - before
                lines.append(f"duration {micros / 1_000_000:.6f}")
        concat.write_text("\n".join(lines) + "\n", encoding="utf8")
        cmd += ["-f", "concat", "-safe", "0", "-i", str(concat)]
    meta = score.paths.cache / (dest.stem + ".ffmeta")
    score.chapters(meta, start, count)
    cmd += [
        "-ss",
        f"{start / FPS:.9f}",
        "-i",
        str(score.paths.cache / "Master.wav"),
        "-f",
        "ffmetadata",
        "-i",
        str(meta),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-map_metadata",
        "2",
        "-map_chapters",
        "2",
        "-c:v",
        "copy",
        "-tag:v",
        C["encoders"][profile]["tag"],
        "-video_track_timescale",
        "24000",
        "-c:a",
        "aac",
        "-b:a",
        C["audio_bitrate"],
        "-af",
        f"atrim=end_sample={count * score.spf},asetpts=PTS-STARTPTS",
        "-ar",
        str(score.rate),
        "-ac",
        "2",
        "-movflags",
        "+faststart",
        str(tmp),
    ]
    sp.run(cmd, check=True)
    expected = [
        max(0, score.start + r["start"] - start / FPS)
        for r in score.q.rows
        if score.start + r["end"] > start / FPS and score.start + r["start"] < (start + count) / FPS
    ]
    if expected and expected[0] > 0:
        initial = probe(tmp)["chapters"]
        if initial and float(initial[0]["start_time"]) == 0:
            align(tmp, round(expected[0] * 1000))
    result = probe(tmp)
    assert len(expected) == len(result["chapters"]) and all(
        abs(float(ch["start_time"]) - t) < 0.002 for ch, t in zip(result["chapters"], expected)
    ), result["chapters"]
    video, sound = result["streams"][:2]
    verify_video(video, width, profile, count)
    assert (
        sound["codec_name"] == "aac" and int(sound["sample_rate"]) == score.rate and sound["channels"] == 2
    )
    assert all(
        abs(float(s["duration"]) - count / FPS) < 0.002 and abs(float(s["start_time"])) < 0.001
        for s in (video, sound)
    )
    with tmp.open("rb") as f:
        head = f.read(2**20)
        assert 0 < head.find(b"moov") < head.find(b"mdat")
    assert result["format"]["tags"].get("artist", "") == score.cfg["artist"]
    if count == score.count:
        assert len(result["chapters"]) == len(score.q.rows)
    tmp.replace(dest)
    write(score.paths.logs / (dest.stem + ".probe.json"), result)
    print(dest.name, len(result["chapters"]), "chapters", dest.stat().st_size, flush=True)
