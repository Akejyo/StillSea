"""Portable layout and media pins. Only the stdlib is required for diagnostics."""

import hashlib
import json
import os
import subprocess as sp
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PORTABLE = Path(sys.executable).resolve().parent == ROOT / "runtime" or (ROOT / "portable.json").exists()
MEDIA = {}
MANIFEST = None


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def tool(name):
    if not PORTABLE:
        return name
    if name not in MEDIA:
        raise RuntimeError(f"Portable {name} unavailable. Run Start StillSea.cmd --check")
    return str(MEDIA[name])


def verify_package():
    global MANIFEST
    if not __debug__:
        raise RuntimeError("Do not use optimized Python. Verification requires assertions")
    if MANIFEST is not None:
        return MANIFEST
    if Path(sys.executable).resolve() != ROOT / "runtime/python.exe" or not sys.flags.isolated:
        raise RuntimeError("Use runtime/python.exe -I -B -X utf8")
    data = json.loads((ROOT / "portable.json").read_text(encoding="utf8"))
    if (
        data["version"] != "3C.1"
        or data["renderer"] != "bin/stillsea-render.exe"
        or data["shaders"] != "bin/shaders"
    ):
        raise ValueError("Unknown portable.json layout")
    for name in [
        data["renderer"],
        *(data["shaders"] + "/" + s + ".cso" for s in ("vs", "ps", "cs", "directed")),
    ]:
        if name not in data["files"]:
            raise ValueError("Incomplete index: " + name)
    for name, expected in data["files"].items():
        p = ROOT / name
        if not p.resolve().is_relative_to(ROOT) or not p.is_file() or digest(p) != expected:
            raise ValueError("Missing or corrupt component / 文件缺失或损坏: " + name)
    # Portable children and system DLL resolution do not need the developer PATH.
    os.environ["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")
    for name in ("PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV", "FFREPORT", "FFMPEG_DATADIR"):
        os.environ.pop(name, None)
    MANIFEST = data
    return data


def workspace(value=None):
    p = Path(value or os.environ.get("STILLSEA_WORKSPACE") or ROOT / "workspace").resolve()
    if PORTABLE and (p == ROOT or (p.is_relative_to(ROOT) and not p.is_relative_to(ROOT / "workspace"))):
        raise ValueError("Select a separate writable --workspace or use the default workspace folder")
    return p


def resolve_media(ws, explicit=None):
    cfg = ws / "stillsea-media.json"
    value = explicit or os.environ.get("STILLSEA_MEDIA")
    if not value and cfg.is_file():
        value = json.loads(cfg.read_text(encoding="utf-8-sig"))["directory"]
    if not value:
        raise ValueError(
            "Core requires FFmpeg + FFprobe 8.1 full_build (Gyan). Set --media-dir or STILLSEA_MEDIA"
        )
    folder = Path(value)
    if folder.drive.startswith("\\"):
        raise ValueError("Choose a local media directory")
    folder = folder.resolve()
    paths = {}
    for name, item in verify_package()["external"].items():
        if name not in ("ffmpeg", "ffprobe"):
            raise ValueError("Invalid media index")
        p = folder / (name + ".exe")
        if (
            p.resolve() != p
            or not p.is_file()
            or p.stat().st_size != item["bytes"]
            or digest(p) != item["sha256"]
        ):
            raise ValueError(f"Missing or mismatched {name}.exe / 缺失或版本不匹配，见 QUICKSTART.md")
        paths[name] = p
    if set(paths) != {"ffmpeg", "ffprobe"}:
        raise ValueError("Missing media pins")
    MEDIA.update(paths)
    os.environ["STILLSEA_MEDIA"] = str(folder)
    return folder


def initialize(ws):
    if PORTABLE:
        data = verify_package()
        if not MEDIA:
            resolve_media(ws)
        return data


def report(ws):
    data = verify_package()
    flags = {
        "integrity": True,
        "D3D11": False,
        "Standard": None,
        "media": False,
        "AAC": None,
        "H264": None,
        "Main10": None,
        "EXR": None,
    }
    details = {}

    def run(name, args):
        try:
            p = sp.run(args, capture_output=True, stdin=sp.DEVNULL, timeout=30)
            flags[name] = p.returncode == 0
            details[name] = (p.stdout + p.stderr).decode("utf8", "replace")[:350]
            return p.stdout
        except (OSError, sp.TimeoutExpired) as e:
            details[name] = str(e)
            flags[name] = False
            return b""

    run("D3D11", [ROOT / data["renderer"], "--probe"])
    try:
        from .assets.cache import Cache
        from PIL import ImageFont
        import fontTools, psutil, numpy

        details["libraries"] = [fontTools.__version__, psutil.__version__, numpy.__version__]
        ImageFont.truetype(str(ROOT / "assets/fonts/ebgaramond-EBGaramond.ttf"), 20)
        from types import SimpleNamespace

        state = Cache(SimpleNamespace(root=ws), "standard").status()
        flags["Standard"] = True
        details["Standard"] = "cached" if state["valid"] else "offline generation available"
    except Exception as e:
        flags["Standard"] = False
        details["Standard"] = str(e)
    try:
        if not MEDIA:
            resolve_media(ws)
        flags["media"] = all(
            run(name, [tool(name), "-version"]).decode().splitlines()[0] == item["version"]
            for name, item in data["external"].items()
        )
        cmd = [tool("ffmpeg"), "-nostdin", "-v", "error", "-f", "lavfi", "-i"]
        run("AAC", cmd + ["anullsrc=r=48000:cl=stereo:d=0.2", "-c:a", "aac", "-f", "null", "-"])
        for test, codec, fmt in [("H264", "h264_nvenc", "nv12"), ("Main10", "hevc_nvenc", "p010le")]:
            run(
                test,
                cmd
                + [
                    "color=s=320x192:d=0.12",
                    "-vf",
                    "format=" + fmt,
                    "-frames:v",
                    "2",
                    "-c:v",
                    codec,
                    "-profile:v",
                    "high" if test == "H264" else "main10",
                    "-f",
                    "null",
                    "-",
                ],
            )
        flags["EXR"] = b" exr " in sp.check_output([tool("ffmpeg"), "-hide_banner", "-decoders"])
    except Exception as e:
        details["media"] = str(e)
    flags["preview"] = all(flags[k] for k in ("D3D11", "Standard", "media", "AAC", "H264"))
    evidence = dict(
        flags=flags,
        details=details,
        python=sys.executable,
        paths=sys.path,
        workspace=str(ws),
        root=str(ROOT),
        media={k: str(p) for k, p in MEDIA.items()},
    )
    if flags["Standard"]:
        evidence["loaded"] = [
            m.path
            for m in psutil.Process().memory_maps()
            if m.path.lower().endswith((".dll", ".pyd", ".exe"))
        ]
    return evidence
