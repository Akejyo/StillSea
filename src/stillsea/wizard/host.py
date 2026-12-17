"""Stdlib-only bootstrap. Also used by scripts/setup.ps1 before the editable install."""

import sys

if __name__ == "__main__" and sys.argv[1:] == ["--python-test"]:
    sys.exit(
        0
        if sys.implementation.name == "cpython"
        and sys.maxsize > 2**32
        and (3, 12) <= sys.version_info[:2] <= (3, 14)
        else 2
    )

import argparse
import contextlib
import msvcrt
import json
import os
import platform
import queue
import re
import shutil
import subprocess as sp
import tempfile
import threading
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
WS = Path(os.environ.get("STILLSEA_WORKSPACE") or ROOT / "workspace").resolve()
PY = [sys.executable, "-I", "-B", "-X", "utf8", "-u"]
COPY = json.loads((HERE / "text.json").read_text(encoding="utf-8"))


class Back(Exception):
    pass


class Failure(Exception):
    pass


def safe(s):
    return "".join(c if c.isprintable() else " " for c in str(s))


class Console:
    def __init__(self, en=False, log=None):
        self.en = en
        if log is not None:
            self.log = log
            return
        self.log = WS / "logs" / f"start-{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}.log"
        try:
            self.log.parent.mkdir(parents=True, exist_ok=True)
            self.log.touch()
        except OSError:
            self.log = Path(tempfile.gettempdir()) / self.log.name
            self.log.touch()

    def t(self, key):
        return COPY[key][int(self.en)]

    def record(self, line):
        with self.log.open("a", encoding="utf8") as f:
            cleaned = re.sub(r"(https?://)[^/\s]+@", r"\1***@", str(line))
            print(time.strftime("%H:%M:%S"), cleaned, file=f)

    def ask(self, key, default="", *, back=True):
        reply = input(self.t(key) + (f" [{default}]" if default else "") + " > ").strip()
        if back and reply.lower() == "/b":
            raise Back
        return reply or default

    def error(self, key):
        self.record(traceback.format_exc())
        print(self.t(key), "\n", self.t("log"), self.log)

    def run(self, label, argv, env=None, fail="failed"):
        begin = time.monotonic()
        stage = self.t(label)
        print(stage, "…", flush=True)
        q = queue.Queue()
        self.record(repr(list(map(str, argv))))
        with sp.Popen(
            argv,
            env=env,
            stdin=sp.DEVNULL,
            stdout=sp.PIPE,
            stderr=sp.STDOUT,
            encoding="utf8",
            errors="replace",
        ) as proc:

            def read():
                try:
                    for line in proc.stdout:
                        q.put(line.rstrip())
                finally:
                    q.put(None)

            threading.Thread(target=read, daemon=True).start()
            last = ""
            tick = begin
            try:
                while True:
                    try:
                        s = q.get(timeout=0.5)
                    except queue.Empty:
                        s = ""
                    if s is None:
                        break
                    if s:
                        self.record(s)
                        last = s
                    if s.startswith("Encoding "):
                        print(self.t("encoding"), safe(s.split(" | completed")[0][9:]))
                        tick = time.monotonic()
                    elif s.startswith(
                        (
                            "Audio ",
                            "Reusing ",
                            "Committed ",
                            "Muxing ",
                            "Generating ",
                            "HLSL ",
                            "Timeline ",
                            "Checkpoint saved",
                        )
                    ) or re.fullmatch(r"[\w.\-]+ \d+%", s):
                        name = s.split()[0]
                        stage = self.t(name) if name in COPY else self.t(label)
                        print(stage, safe(s.partition(" ")[2]) if name in COPY else safe(s))
                        tick = time.monotonic()
                    if time.monotonic() - tick >= 4:
                        tick = time.monotonic()
                        print(stage, f"… {tick - begin:.0f} s", flush=True)
                status = proc.wait()
            except KeyboardInterrupt:
                try:
                    proc.wait(3)
                except (KeyboardInterrupt, sp.TimeoutExpired):
                    proc.terminate()
                raise
        self.record(f"exit={status} elapsed={time.monotonic() - begin:.3f}")
        if status:
            if status in (130, -1073741510, 3221225786):
                raise KeyboardInterrupt
            for fragment, reason in (
                ("Active writer", "busy"),
                ("Insufficient", "space"),
                ("Permission", "permission"),
                ("No space", "space"),
                ("Missing or damaged astronomical", "broken"),
            ):
                if fragment in last:
                    fail = reason
            raise Failure(fail)
        print("✓", self.t(label), f"{time.monotonic() - begin:.1f} s")
        return last


def probe(args, timeout=15):
    try:
        return (
            sp.check_output(
                args,
                stderr=sp.STDOUT,
                stdin=sp.DEVNULL,
                timeout=timeout,
                encoding="utf8",
                errors="replace",
            ).strip()
            or "OK"
        )
    except (OSError, sp.SubprocessError):
        return ""


def can_write(folder, need=0):
    while not folder.exists() and folder != folder.parent:
        folder = folder.parent
    try:
        if shutil.disk_usage(folder).free < need:
            return "space"
        with tempfile.TemporaryFile(dir=folder):
            pass
    except OSError:
        return "permission"
    return ""


def check(ui, engine=None, full=True):
    if __package__:
        from .. import runtime
        if runtime.PORTABLE:
            from ..portable import check as diagnostic
            return diagnostic(WS)
    results = {}

    def item(name, ok, hint=None, info=""):
        results[name] = ok
        ui.record(f"{name} = {ok} {safe(info)}")
        print(f"[{ui.t('unknown' if ok is None else 'ok' if ok else 'missing')}] {name}", safe(info))
        if ok is False and hint:
            print("   ", ui.t(hint))

    item(
        "Windows x64 / CPython 3.12–3.14",
        platform.machine().upper() == "AMD64"
        and sys.platform == "win32"
        and sys.maxsize > 2**32
        and (3, 12) <= sys.version_info[:2] <= (3, 14),
        "python",
        sys.version.split()[0],
    )
    item(
        "venv + bundled pip",
        bool(probe(PY + ["-c", "import venv, ensurepip;print(ensurepip.version())"])),
        "python",
    )
    for name, folder in [("Source", ROOT), ("Workspace", WS)]:
        issue = can_write(folder, 128 * 2**20)
        item(name, not issue, issue)
    vswhere = (
        Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft Visual Studio/Installer/vswhere.exe"
    )
    vs = probe(
        [
            vswhere,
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
    item("MSVC x64", bool(vs and list(Path(vs).glob("VC/Tools/MSVC/*/bin/Hostx64/x64/cl.exe"))), "vs")
    kits = Path(os.environ.get("ProgramFiles(x86)", "")) / "Windows Kits/10"
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows Kits\Installed Roots"
        ) as k:
            kits = Path(winreg.QueryValueEx(k, "KitsRoot10")[0])
    except OSError:
        pass
    sdk = [
        p.name
        for p in (kits / "Include").glob("*")
        if (p / "um/d3d11.h").is_file() and (kits / "Lib" / p.name / "um/x64/d3d11.lib").is_file()
    ]
    item("Windows SDK", bool(sdk), "vs", ", ".join(sdk))
    cmake = shutil.which("cmake") or (
        Path(vs) / "Common7/IDE/CommonExtensions/Microsoft/CMake/CMake/bin/cmake.exe" if vs else "cmake"
    )
    ver = re.search(r"version (\d+)\.(\d+)", probe([cmake, "--version"]))
    item(
        "CMake 3.24+",
        bool(ver and tuple(map(int, ver.groups())) >= (3, 24)),
        "cmake",
        ver[0] if ver else "",
    )
    for tool in ("ffmpeg", "ffprobe"):
        raw = probe([tool, "-version"])
        item(tool, bool(raw), "media", " ".join(raw.split()[:3]))
    if engine is None:
        engine = WS / "build/bin/stillsea-render.exe"
    gpu = probe(["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"])
    item("GPU / driver", True if gpu else None, info=gpu)
    device = probe([engine, "--probe"]) if engine.is_file() else None
    item("D3D11", None if device is None else bool(device), "gpu", device or ui.t("after"))
    if full:
        for codec, fmt, profile, size in [
            ("h264", "nv12", "high", "1920x1080"),
            ("hevc", "p010le", "main10", "3840x2160"),
        ]:
            ok = None
            if results["ffmpeg"]:
                args = [
                    "ffmpeg",
                    "-nostdin",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    f"color=s={size}:r=24:d=0.2",
                    "-vf",
                    "format=" + fmt,
                    "-frames:v",
                    "2",
                    "-c:v",
                    codec + "_nvenc",
                    "-profile:v",
                    profile,
                    "-bsf:v",
                    codec + "_metadata=colour_primaries=1",
                    "-f",
                    "null",
                    "-",
                ]
                ok = bool(probe(args))
            item(codec + "_nvenc " + profile, ok, "gpu")
        item(
            "AAC",
            bool(
                probe(
                    [
                        "ffmpeg",
                        "-v",
                        "error",
                        "-nostdin",
                        "-f",
                        "lavfi",
                        "-i",
                        "anullsrc=r=48000:cl=stereo",
                        "-frames:a",
                        "2",
                        "-c:a",
                        "aac",
                        "-f",
                        "null",
                        "-",
                    ]
                )
            )
            if results["ffmpeg"]
            else None,
            "media",
        )
        item(
            "EXR / gbrpf16le",
            "gbrpf16le" in probe(["ffmpeg", "-hide_banner", "-pix_fmts"])
            and " exr " in probe(["ffmpeg", "-hide_banner", "-decoders"])
            if results["ffmpeg"]
            else None,
            "media",
        )
    item(
        "PNG / D3D11 + media",
        False if not results["ffmpeg"] or not results["ffprobe"] else results["D3D11"],
        "stillhint",
    )
    summary = ui.log.with_suffix(".share.json")
    summary.write_text(json.dumps(results, indent=2), encoding="utf8")
    print(ui.t("share"), summary)
    print(ui.t("log"), ui.log)
    return results


HEALTH = """
import sys, pathlib, tomllib, importlib.metadata as md
root = pathlib.Path(sys.argv[1])
assert pathlib.Path(sys.prefix).resolve()==pathlib.Path(sys.argv[2]).resolve()
import pip, stillsea, numpy, PIL.Image, fontTools, psutil, stillsea.cli
assert pathlib.Path(stillsea.__file__).resolve().parent==root/'src/stillsea'
for spec in tomllib.loads((root/'pyproject.toml').read_text(encoding='utf8'))['project']['dependencies']:
    k,v=spec.split('==')
    assert md.version(k)==v
from stillsea.paths import Paths
from stillsea.rendering.build import ready
print("HOT" if ready(Paths(sys.argv[3], create=False)) else "COLD")
"""


def find_env(ui=None):
    import itertools

    for idx in itertools.count():
        v = ROOT / (".venv" if not idx else f".venv-repair-{idx}")
        if not v.exists():
            return v, ""
        exe = v / "Scripts/python.exe"
        if exe.is_file():
            state = probe([exe, "-I", "-X", "utf8", "-c", HEALTH, ROOT, v, WS], 30)
            if state in ("HOT", "COLD"):
                return v, state
            if ui:
                ui.record(f"Failed local environment check {v}")


def install(ui, v, wheels):
    env = dict(
        os.environ, PIP_DISABLE_PIP_VERSION_CHECK="1", PIP_NO_INPUT="1", PIP_REQUIRE_VIRTUALENV="true"
    )
    if wheels:
        if not wheels.is_dir() or not list(wheels.glob("*.whl")):
            raise Failure("wheels")
        env.update(PIP_NO_INDEX="1", PIP_FIND_LINKS=wheels.resolve().as_uri(), PIP_CONFIG_FILE=os.devnull)
    if not v.exists():
        ui.run("venv", [sys._base_executable, "-I", "-X", "utf8", "-m", "venv", v], fail="python")
    if v.is_symlink() or v.resolve().parent != ROOT:
        raise Failure("permission")
    cmd = [v / "Scripts/python.exe", "-I", "-X", "utf8", "-m", "pip"]
    ui.run("pip", cmd + ["install", "-e", ROOT], env, "piphelp")
    ui.run("pipcheck", cmd + ["check"], env, "piphelp")


@contextlib.contextmanager
def lock(path):
    with path.open("a+b") as handle:
        handle.seek(0)
        try:
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            raise Failure("busy") from exc
        yield


def bootstrap(ui, a):
    wheels = os.environ.get("STILLSEA_WHEELS")
    if a.setup_only:
        with lock(ROOT / ".setup.writer.lock"):
            install(ui, ROOT / ".venv", Path(wheels) if wheels else None)
        return 0
    print("\n   StillSea   /   静止的海      Windows   ·   24 fps   ·   SDR BT.709")
    print(ui.t("log"), ui.log)
    print(ui.t("workspace"), WS)
    while True:
        v, state = find_env(ui)
        exe = v / "Scripts/python.exe"
        print(ui.t("env"), v, state or ui.t("new"))
        if state:
            print(ui.t("ready") if state == "HOT" else ui.t("needsbuild"))
        if not state and a.check:
            print(ui.t("fixenv"))
        if a.check:
            if state == "COLD":
                print(ui.t("buildnote"))
            results = check(ui)
            return 2 if state != "HOT" or False in results.values() else 0
        if state == "HOT":
            if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
                print(ui.t("media"))
            break
        check(ui, full=False)
        if not state:
            if v.name != ".venv":
                print(ui.t("separate"))
            print(
                ui.t("setup"),
                ui.t("offline") if wheels or os.environ.get("PIP_NO_INDEX") else ui.t("online"),
            )
        print(ui.t("buildnote"))
        if a.batch and not a.yes:
            return 1
        reply = "y" if a.yes else ui.ask("consent", "n")
        if reply.lower() == "e":
            ui.en = not ui.en
            continue
        if reply.lower() == "r":
            continue
        if reply.lower() == "w" and not state:
            wheels = ui.ask("wheelpath").strip('"')
            if not wheels:
                continue
        elif reply.lower() != "y":
            return 1
        issue = can_write(WS, 256 * 2**20) or (not state and can_write(ROOT, 512 * 2**20))
        if issue:
            raise Failure(issue)
        if not state:
            with lock(ROOT / ".setup.writer.lock"):
                v, current = find_env()
                if not current:
                    install(ui, v, Path(wheels) if wheels else None)
                exe = v / "Scripts/python.exe"
        if probe([exe, "-I", "-X", "utf8", "-c", HEALTH, ROOT, v, WS], 30) not in ("HOT", "COLD"):
            raise Failure("piphelp")
        try:
            ui.run("build", [exe, "-I", "-X", "utf8", "-u", "-m", "stillsea", "build"], fail="buildhelp")
        except Failure:
            if a.batch:
                raise
            ui.error("buildhelp")
            if ui.ask("limited", "r").lower() == "r":
                continue
        break
    if a.prepare_only:
        return 0
    return sp.call([exe, "-I", "-X", "utf8", "-u", "-m", "stillsea.wizard", str(ui.log), str(int(ui.en))])


def main():
    p = argparse.ArgumentParser()
    for name in ("check", "en", "yes", "batch", "setup-only", "prepare-only"):
        p.add_argument("--" + name, action="store_true")
    a = p.parse_args()
    ui = Console(a.en)
    while True:
        try:
            if a.check or a.setup_only:
                return bootstrap(ui, a)
            if can_write(WS):
                raise Failure("permission")
            with lock(WS / ".wizard.writer.lock"):
                return bootstrap(ui, a)
        except (KeyboardInterrupt, EOFError, Back):
            print(ui.t("cancel"))
            return 130
        except Exception as e:
            ui.error(
                str(e)
                if isinstance(e, Failure)
                else "permission"
                if isinstance(e, PermissionError)
                else "failed"
            )
            if a.batch or a.check or a.setup_only or a.yes or not sys.stdin.isatty():
                return 2
            if input(ui.t("retry") + " > ").lower() != "r":
                return 2


if __name__ == "__main__":
    sys.exit(main())
