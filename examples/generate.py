"""Generate all local examples under the selected workspace."""

import argparse
import shutil
import subprocess as sp
import sys
from pathlib import Path

from stillsea.paths import ROOT, Paths

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=Path)
    p = Paths(parser.parse_args().workspace)
    sp.run([sys.executable, ROOT / "examples/minimal/generate.py", "--workspace", p.root], check=True)
    for src in sorted((ROOT / "examples").glob("*/*.json")):
        if src.parent.name == "minimal":
            continue
        folder = p.input / src.parent.name
        folder.mkdir(exist_ok=True)
        shutil.copyfile(src, folder / src.name)
        if src.stem == "project":
            print(folder / src.name)
