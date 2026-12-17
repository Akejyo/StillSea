import argparse
import json
import sys
from pathlib import Path
from contextlib import redirect_stdout
from ..paths import Paths, read
from ..progress import exclusive
from . import execute


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Local StillSea creation steps. See docs/STUDIO.md")
    parser.add_argument("--workspace", type=Path)
    parser.add_argument("--request", type=Path, required=True, help="Local UTF-8 JSON operation")
    parser.add_argument(
        "--allow-root",
        type=Path,
        action="append",
        default=[],
        help="Authorized local input directory (repeatable)",
    )
    try:
        if not __debug__:
            raise RuntimeError("Verification requires Python without -O")
        args = parser.parse_args()
        with redirect_stdout(sys.stderr):
            paths = Paths(args.workspace)
            req = args.request.resolve(strict=True)
            roots = [p.resolve(strict=True) for p in args.allow_root]
            if any(not p.is_dir() or p.drive.startswith("\\") for p in roots):
                raise ValueError("Use local input directories")
            with exclusive(paths):
                result = execute(paths, read(req), req.parent, roots)
        print(json.dumps(dict(ok=True, result=result), ensure_ascii=False, allow_nan=False))
    except Exception as e:
        print(
            json.dumps(dict(ok=False, error=str(e) or repr(e), kind=type(e).__name__), ensure_ascii=False)
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
