"""Interactive terminal. Media work always goes through the installed CLI."""

import json
import os
import shutil
import sys
from pathlib import Path

from ..assets.manifest import manifest, selection
from ..paths import Paths, ROOT
from ..progress import exclusive
from ..project import load
from .create import collect, configure, demo
from ..preview import selection as choose_preview
from .host import Back, Console, Failure, PY, WS, can_write, check, safe


def cli(ui, label, *args, fail="failed", data=False):
    cmd = PY + ["-m", "stillsea", *args, "--workspace", WS]
    if data:
        cmd.append("--json")
    last = ui.run(label, cmd, fail=fail)
    if data:
        return json.loads(last)
    return cmd


def again(ui, cmd):
    # PowerShell single-quoted literals prevent evaluation of paths, including $ and quotes.
    cmd = cmd.copy()
    idx = cmd.index("--output") + 1
    cmd[idx] = available(cmd[idx])
    from .. import runtime
    if runtime.PORTABLE:
        print("$env:STILLSEA_MEDIA = '" + os.environ["STILLSEA_MEDIA"].replace("'", "''") + "'")
    print(ui.t("command"), "\n& " + " ".join("'" + str(a).replace("'", "''") + "'" for a in cmd))


def asset(ui, action, *tail):
    return cli(
        ui, "asset_" + action, "assets", action, "astronomical", *tail, fail="assethelp", data=True
    )


def assets(ui, required=False):
    items = manifest("astronomical")["files"]
    while True:
        state = asset(ui, "status")
        remaining = sum(i["bytes"] for i in items if not state["sources"][i["name"]])
        print("Astronomical v1  ·  NASA SVS / LROC + LOLA / Deep Star Maps 2020")
        print(ui.t("cached") if state["valid"] else ui.t("broken"))
        print(
            ui.t("remaining"),
            f"{remaining / 1e6:.2f} MB / {sum(i['bytes'] for i in items) / 1e6:.2f} MB",
            ui.t("free"),
            f"{shutil.disk_usage(WS).free / 2**30:.2f} GiB",
        )
        print(WS / "assets", "\n", ROOT / "docs/ASSET_LICENSE_AUDIT.md")
        if required and state["valid"]:
            return
        op = ui.ask("asset_menu", "b").lower()
        if op == "b":
            if required:
                raise Back
            return
        if op == "i":
            folder = ui.ask("official").strip('"')
            if not folder:
                continue
            asset(ui, "import", "--from", Path(folder).resolve())
            asset(ui, "build")
        elif op == "d":
            if remaining and ui.ask("online_ask", "n").lower() != "y":
                print(ui.t("declined"))
                continue
            asset(ui, "install")
        elif op != "v":
            continue
        asset(ui, "verify")
        print(ui.t("cached"))
        if required:
            return


def validate(ui, path):
    spec = load(path)
    if selection(spec) == "astronomical":
        assets(ui, True)
    result = cli(ui, "validate", "validate", "--project", path, "--details", data=True, fail="badproject")
    print("\n", safe(spec["title"]), " · ", result["scene"], " · ", result["asset_pack"])
    for r in result["rows"]:
        print(
            r["number"],
            safe(r["title"]),
            f"{r['decoded_samples'] / 48000:.3f} s  @ {r['film_start']:.3f} s",
        )
    print(ui.t("length"), f"{result['frames'] / 24:.3f} s · {result['frames']} frames")
    print(ui.t("profiles"))
    return result


def available(path):
    name = path
    n = 1
    while name.exists() or name.with_suffix(".partial.mp4").exists():
        n += 1
        name = path.with_stem(path.stem + f"-{n}")
    return name


def output(ui, paths, project, info, action, quick=False):
    frame = action == "f"
    short = action in ("f", "p")
    op = {"f": "frame", "p": "preview", "r": "render", "u": "resume", "t": "render"}[action]
    args = [op, "--project", project, "--profile", "preview" if short else "final"]
    if short:
        chosen = None if quick else ui.ask("second" if frame else "range") or None
        try:
            selected = choose_preview(info,frame,chosen)
        except (ValueError, OverflowError):
            raise Failure("badtime")
        start,end = selected["film"]
        print(ui.t("sample"),selected["mode"], f"[{start:.5f}, {end:.5f}) s · {selected['frames']} frames")
        for warning in selected["warnings"]:
            print(ui.t(warning))
        if frame:
            args.extend(["--time",str(start)])
        elif selected["mode"]=="absolute":
            args.extend(["--start",str(start),"--duration",str(selected["frames"]/24)])
        else:
            args.extend(["--mode",selected["mode"]])
            if selected["mode"]=="track":
                args.extend(["--track","id:"+selected["occurrence"]])
    else:
        info = validate(ui, project)
        if action == "t":
            print(ui.t("stop"))
        step = info.get("settings", {}).get("output", {}).get("segment_seconds", 180)
        duration = info["frames"] / 24
        if action == "t" and duration <= step:
            raise Failure("nostop")
        if action == "t":
            args.extend(["--stop-after", "1"])
        args.extend(["--segment-seconds", str(step)])
    dest = available(paths.output / ("Still.png" if frame else "Preview.mp4" if short else "Film.mp4"))
    args.extend(["--output", dest, "--new-output"])
    if not short:
        print(
            ui.t("final"),
            project,
            "\n",
            f"{duration:.3f} s   3840 × 2160   HEVC Main10   {step} s/segment",
            "\n",
            dest,
        )
        if ui.ask("confirm").upper() != "RENDER":
            print(ui.t("declined"))
            return
    error = can_write(paths.output, 64 * 2**20)
    if error:
        raise Failure(error)
    cmd = cli(ui, "frame" if frame else "encoding", *args, fail="stillhint" if frame else "moviehelp")
    if action == "t":
        print(ui.t("cancel"))
        return
    if not dest.is_file():
        raise Failure("failed")
    print(ui.t("done"), dest)
    again(ui, cmd)
    while True:
        reply = ui.ask("open", "b").lower()
        if reply == "o":
            os.startfile(dest)
        elif reply == "d":
            os.startfile(dest.parent)
        else:
            break


def session(ui, paths, path, quick=False):
    while True:
        print(ui.t("project"), path)
        info = validate(ui, path)
        if quick:
            output(ui, paths, path, info, "f", True)
            if ui.ask("first_movie", "n").lower() == "y":
                output(ui, paths, path, info, "p", True)
            return
        while True:
            op = ui.ask("actions", "b").lower()
            if op in ("b", "s"):
                if op == "s":
                    print(ui.t("saved"), path)
                return
            if op == "e":
                with exclusive(paths):
                    path = configure(ui, paths, path)
                break
            if op in ("f", "p", "r", "u", "t"):
                try:
                    output(ui, paths, path, info, op)
                except Failure as e:
                    ui.error(str(e))
                    if not sys.stdin.isatty():
                        raise
                except Back:
                    continue


def help_page(ui):
    while True:
        check(ui)
        print(ui.t("cancel"), "\n", ui.t("support"))
        act = ui.ask("help", "b").lower()
        if act == "l":
            os.startfile(ui.log.parent)
        elif act == "r":
            continue
        else:
            return


def menu(ui):
    paths = Paths()
    print(ui.t("output"), paths.output)
    print(ui.t("support"))
    status = paths.root / "assets" / "generated" / "astronomical-v1"
    print(
        "Standard · " + ui.t("local"),
        "   Astronomical v1 · " + ui.t("unchecked" if status.is_dir() else "optional"),
    )
    while True:
        try:
            op = ui.ask("menu", "q", back=False).lower()
            if op == "q":
                return 0
            if op == "e":
                ui.en = not ui.en
                continue
            if op == "a":
                with exclusive(paths):
                    project = demo(paths)
                session(ui, paths, project, True)
            elif op == "b":
                doc = collect(ui)
                if isinstance(doc, dict):
                    with exclusive(paths):
                        doc = configure(ui, paths, doc)
                session(ui, paths, doc)
            elif op == "c":
                assets(ui)
            elif op == "d":
                help_page(ui)
            else:
                print(ui.t("invalid"))
        except Back:
            continue
        except EOFError:
            raise
        except Exception as e:
            reason = (
                str(e)
                if isinstance(e, Failure)
                else "busy"
                if "Active writer" in str(e)
                else "badproject"
            )
            ui.error(reason)
            if not sys.stdin.isatty():
                return 2


def main():
    ui = Console(sys.argv[2] == "1", Path(sys.argv[1]))
    try:
        return menu(ui)
    except (EOFError, KeyboardInterrupt):
        print(ui.t("cancel"))
        return 130
    except Exception:
        ui.error("permission")
        return 2


if __name__ == "__main__":
    sys.exit(main())
