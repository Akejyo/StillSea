"""Portable Core entry. Never bootstraps a development environment."""

import argparse
import json
import os
import sys
from . import runtime as rt


def check(ws):
    result = rt.report(ws)
    for name, ok in result["flags"].items():
        print(
            {True: "[OK]", False: "[FAIL]", None: "[untested / 未检测]"}[ok],
            name,
            result["details"].get(name, "") if ok != True else "",
        )
    if not result["flags"]["Main10"]:
        print("4K Main10 unavailable or untested. H.264 preview is checked independently.")
    file = ws / "logs" / f"portable-{os.getpid()}.json"
    file.parent.mkdir(exist_ok=True, parents=True)
    file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8")
    print(file)
    return 0 if result["flags"]["preview"] else 2


def main():
    try:
        data = rt.verify_package()
        parser = argparse.ArgumentParser(description="StillSea Portable Core")
        parser.add_argument("--workspace")
        parser.add_argument("--media-dir")
        parser.add_argument("--check", action="store_true")
        parser.add_argument("--batch", action="store_true")
        parser.add_argument("--en", action="store_true")
        args = parser.parse_args()
        ws = rt.workspace(args.workspace)
        os.environ["STILLSEA_WORKSPACE"] = str(ws)
        from .wizard.host import Console, can_write, lock

        print("StillSea", data["version"], "· Portable Core · x64\n工作区 / Workspace", ws)
        err = can_write(ws, 64 * 2**20)
        if err:
            raise ValueError(err + " / 请指定有足够空间的可写目录。Set STILLSEA_WORKSPACE or --workspace")
        ws.mkdir(exist_ok=True, parents=True)
        ui = Console(args.en)
        print(ui.t("log"), ui.log)
        if args.check and not args.media_dir:
            return check(ws)
        with lock(ws / ".wizard.writer.lock"):
            folder = args.media_dir
            while True:
                try:
                    resolved = rt.resolve_media(ws, folder)
                    break
                except (ValueError, OSError) as e:
                    print(e)
                    if args.batch or args.check or not sys.stdin.isatty():
                        return 2
                    folder = (
                        input(
                            "粘贴含 ffmpeg.exe 和 ffprobe.exe 的 bin 目录，回车退出 / Local bin folder > "
                        )
                        .strip()
                        .strip('"')
                    )
                    if not folder:
                        return 130
            if folder:
                from .paths import write

                write(ws / "stillsea-media.json", {"directory": str(resolved)})
            if args.check:
                return check(ws)
            print("A 快速体验 · B 打开项目或音乐 · D 检查 / A First Light · B Create · D Diagnostics")
            from .wizard.__main__ import menu

            return menu(ui)
    except (KeyboardInterrupt, EOFError):
        return 130
    except Exception as e:
        print(
            "StillSea Core:",
            str(e) or repr(e),
            "\n检查工作区和媒体路径，组件损坏请完整解压到新目录。Check paths or re-extract to a new folder.",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    sys.exit(main())
