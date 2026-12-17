"""FP16 scene to limited-range YUV over a pipe."""

from stillsea import runtime
import json
import shutil
import subprocess as sp
import threading
import time

import psutil

from stillsea.paths import ROOT, SHADERS, read, write

C = read(ROOT / "presets/film.json")


def command(paths, frames, pack, width, bits):
    return [paths.exe, str(width), str(width * 9 // 16), frames, pack, str(bits), paths.cso, paths.tex]


FPS = C["fps"]


def probe(p):
    return json.loads(
        sp.check_output(
            [
                runtime.tool("ffprobe"),
                "-v",
                "error",
                "-show_format",
                "-show_chapters",
                "-show_streams",
                "-of",
                "json",
                str(p),
            ]
        )
    )


def vui(profile):
    codec = "hevc" if C["encoders"][profile]["bits"] == 10 else "h264"
    return [
        "-bsf:v",
        codec
        + "_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0:chroma_sample_loc_type=1",
    ]


def encoding(width, profile, src="pipe:0", repeat=0):
    enc = C["encoders"][profile]
    return [
        runtime.tool("ffmpeg"),
        "-v",
        "error",
        "-y",
        "-nostdin",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "p010le" if enc["bits"] == 10 else "nv12",
        "-s",
        f"{width}x{width * 9 // 16}",
        "-framerate",
        str(FPS),
        "-stream_loop",
        str(repeat),
        "-i",
        src,
        "-an",
        "-c:v",
        enc["codec"],
        "-profile:v",
        enc["profile"],
        "-preset",
        enc["preset"],
        "-tune",
        "hq",
        "-rc",
        "vbr",
        "-b:v",
        "0",
        "-cq",
        str(enc["cq"]),
        "-rc-lookahead",
        str(enc["lookahead"]),
        "-bf",
        "3",
        "-g",
        str(2 * FPS),
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_range",
        "tv",
        "-chroma_sample_location",
        "center",
        "-tag:v",
        enc["tag"],
        "-video_track_timescale",
        "24000",
    ] + vui(profile)


def stats(stop, samples, pids):
    processes = [psutil.Process(p) for p in pids]
    for p in processes:
        p.cpu_percent()
    while not stop.wait(0.9):
        try:
            row = {
                "cpu_system": psutil.cpu_percent(),
                "cpu_pair": sum(p.cpu_percent() for p in processes) / psutil.cpu_count(),
                "rss_MiB": round(sum(p.memory_info().rss for p in processes) / 2**20, 1),
            }
            if not runtime.PORTABLE and shutil.which("nvidia-smi"):
                try:
                    out = sp.check_output(
                        [
                            "nvidia-smi",
                            "--query-gpu=memory.used,utilization.gpu,utilization.encoder",
                            "--format=csv,noheader,nounits",
                        ],
                        timeout=4,
                        creationflags=sp.CREATE_NO_WINDOW,
                    )
                    for key, n in zip(
                        ("gpu_MiB", "gpu_load", "nvenc_load"), out.decode().splitlines()[0].split(",")
                    ):
                        if n.strip().isdigit():
                            row[key] = int(n)
                except (Exception,):
                    pass
            samples.append(row)
        except psutil.Error:
            break


def verify_video(s, width, profile, count):
    enc = C["encoders"][profile]
    assert (s["width"], s["height"], int(s["nb_frames"])) == (width, width * 9 // 16, count), s
    assert s["r_frame_rate"] == f"{FPS}/1" and s["pix_fmt"] == (
        "yuv420p10le" if enc["bits"] == 10 else "yuv420p"
    )
    assert s["color_range"] == "tv" and s["profile"] == ("Main 10" if enc["bits"] == 10 else "High")
    assert s["codec_tag_string"] == enc["tag"] and all(
        s[k] == "bt709" for k in ["color_space", "color_transfer", "color_primaries"]
    )


def render(paths, label, frames, pack, width, profile, dest, progress=None):
    start = time.perf_counter()
    count = frames.stat().st_size // 448
    bits = C["encoders"][profile]["bits"]
    output = dest.with_suffix(".partial.mp4")
    log = paths.logs / (label + ".render.log")
    samples = []
    stop = threading.Event()
    print(label, count, width, profile, flush=True)
    with (
        log.open("w") as err,
        sp.Popen(
            command(paths, frames, pack, width, bits), cwd=SHADERS, stdout=sp.PIPE, stderr=err
        ) as film,
    ):
        try:
            with sp.Popen(encoding(width, profile) + [str(output)], stdin=film.stdout) as enc:
                film.stdout.close()
                th = threading.Thread(target=stats, args=(stop, samples, [film.pid, enc.pid]), daemon=True)
                th.start()
                if progress:
                    with log.open("r") as tail:
                        current = 0
                        while enc.poll() is None:
                            for line in tail:
                                if line.strip().endswith("frames") and line.split()[0].isdigit():
                                    current = int(line.split()[0])
                            progress.show(current)
                            try:
                                enc.wait(timeout=1.75)
                            except sp.TimeoutExpired:
                                pass
                if enc.wait() or film.wait():
                    raise RuntimeError("encoder/renderer failed: " + str(log))
        finally:
            stop.set()
            if film.poll() is None:
                film.kill()
    elapsed = time.perf_counter() - start
    th.join(5)
    info = json.loads(log.read_text().splitlines()[-1])
    assert info["frames"] == count
    info.update(
        elapsed=elapsed,
        fps=count / elapsed,
        bytes=output.stat().st_size,
        free=shutil.disk_usage(paths.root).free,
        samples=samples,
    )
    write(paths.logs / (label + ".json"), info)
    verify_video(probe(output)["streams"][0], width, profile, count)
    output.replace(dest)
    print(label, round(count / elapsed, 2), "fps", flush=True)
