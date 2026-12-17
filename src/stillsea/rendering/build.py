"""Release builds and device checks. No installed engine required."""

import os
import platform
import shutil
import subprocess as sp
import sys
from pathlib import Path

from stillsea import runtime
from stillsea.paths import ROOT, SHADERS, read, sha, write


def toolchain():
    vs = Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft Visual Studio/Installer/vswhere.exe"
    home = None
    if vs.is_file():
        line = (
            sp.check_output(
                [
                    str(vs),
                    "-latest",
                    "-products",
                    "*",
                    "-requires",
                    "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
                    "-property",
                    "installationPath",
                    "-utf8",
                ]
            )
            .decode("utf8")
            .strip()
        )
        if line:
            home = Path(line)
    tool = shutil.which("cmake")
    if not tool and home:
        tool = home / "Common7/IDE/CommonExtensions/Microsoft/CMake/CMake/bin/cmake.exe"
    if not tool or not Path(tool).is_file():
        raise RuntimeError("Install VS Desktop development with C++, CMake and a Windows SDK")
    return str(tool), home


def hashes(paths):
    return [
        sha(p) if p.is_file() else None
        for p in [paths.exe, *[paths.cso / (s + ".cso") for s in ["vs", "ps", "cs", "directed"]]]
    ]


def ready(paths):
    if runtime.PORTABLE:
        layout = runtime.verify_package()
        return paths.exe == ROOT / layout["renderer"] and paths.cso == ROOT / layout["shaders"]
    try:
        current = hashes(paths)
        return None not in current and read(paths.cso / "build.json") == current
    except (OSError, ValueError):
        return False


def build(paths, force=False):
    if runtime.PORTABLE:
        if force or not ready(paths):
            raise RuntimeError("Portable is precompiled. Restore the Core package.")
        return
    stamp = paths.cso / "build.json"
    if not force and ready(paths):
        return
    cmake, _ = toolchain()
    sp.run([cmake, "-S", ROOT, "-B", paths.build, "-A", "x64"], check=True, stdout=sys.stderr)
    sp.run(
        [cmake, "--build", paths.build, "--config", "Release", "--parallel"], check=True, stdout=sys.stderr
    )
    if not paths.exe.exists():
        raise RuntimeError("Missing Release executable")
    for entry in ["vs", "ps", "cs", "directed"]:
        (paths.cso / (entry + ".cso")).unlink(missing_ok=True)
    sp.run([paths.exe, "--probe"], check=True, stdout=sys.stderr)
    print("HLSL vs / ps / cs / directed", flush=True)
    sp.run([paths.exe, "--compile", paths.cso], cwd=SHADERS, check=True, stdout=sys.stderr)
    if sp.check_output([paths.exe, "--layout"]).split() != [b"448", b"384", b"16"]:
        raise RuntimeError("Packet ABI mismatch")
    write(stamp, hashes(paths))


def doctor(paths):
    if runtime.PORTABLE:
        from ..portable import check

        if check(paths.root):
            raise RuntimeError("Portable check failed")
        return
    from importlib.metadata import version

    print(
        "Python",
        sys.version.split()[0],
        platform.machine(),
        "free GiB",
        round(shutil.disk_usage(paths.root).free / 2**30, 1),
    )
    for pkg in ["numpy", "Pillow", "fonttools", "psutil"]:
        print(pkg, version(pkg))
    cmake, vs = toolchain()
    print(
        sp.check_output([cmake, "--version"]).decode().splitlines()[0],
        "MSVC toolset",
        vs and [v.name for v in (vs / "VC/Tools/MSVC").glob("*")],
    )
    media = {name: shutil.which(name) for name in ("ffmpeg", "ffprobe")}
    missing = [name for name, path in media.items() if not path]
    if missing:
        raise RuntimeError(
            "Missing " + ", ".join(missing)
            + " on PATH. Verify both tools and add their bin directory to PATH. See docs/FFMPEG.md"
        )
    for app in media.values():
        print(sp.check_output([app, "-version"]).decode().splitlines()[0])
    for name, fmt in [("h264_nvenc", "nv12"), ("hevc_nvenc", "p010le")]:
        sp.run(
            [
                media["ffmpeg"],
                "-v",
                "error",
                "-nostdin",
                "-f",
                "lavfi",
                "-i",
                "color=s=320x192:d=0.1",
                "-vf",
                "format=" + fmt,
                "-frames:v",
                "1",
                "-c:v",
                name,
                "-f",
                "null",
                "-",
            ],
            check=True,
        )
        print(name, fmt, "OK")
    for path in [
        "scenes/moonlit-sea/world.json",
        "shaders/Film.hlsl",
        "presets/bbca.json",
        "presets/film.json",
    ]:
        if not (ROOT / path).is_file():
            raise FileNotFoundError(path)
    for v in read(ROOT / "presets/bbca.json")["Fonts"].values():
        if not v["System"] and not (ROOT / "assets/fonts" / v["File"]).is_file():
            raise FileNotFoundError(v["File"])
    for k, v in read(ROOT / "presets/bbca.json")["Fonts"].items():
        if v["System"] and not (Path(os.environ["WINDIR"]) / "Fonts" / v["File"]).exists():
            print("Optional system font unavailable, using fallback:", k)
    if shutil.which("nvidia-smi"):
        sp.run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv"], check=False)
    build(paths)
    sp.run([paths.exe, "--probe"], check=True, stdout=sys.stderr)
    print(
        "Compiler/SDK",
        [
            (p.name)
            for p in (Path(os.environ["ProgramFiles(x86)"]) / "Windows Kits/10/Include").glob("*/")
            if (p / "um/d3d11.h").is_file()
        ],
    )
