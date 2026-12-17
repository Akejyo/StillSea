"""Exercise Studio from outside the checkout on an authorized local v2 project."""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def run(workspace, project):
    with tempfile.TemporaryDirectory(dir=workspace) as tmp:
        req = Path(tmp) / "作業 & request.json"

        def step(op, **fields):
            req.write_text(json.dumps(dict(operation=op, **fields)), encoding="utf8")
            result = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-X",
                    "utf8",
                    "-m",
                    "stillsea.studio",
                    "--request",
                    req,
                    "--workspace",
                    workspace,
                    "--allow-root",
                    project.parent,
                ],
                cwd=tmp,
                stdout=subprocess.PIPE,
                stdin=subprocess.DEVNULL,
                check=True,
            )
            return json.loads(result.stdout)["result"]

        assert step("capabilities")["ready"]
        original = step("import", project=str(project), request="Retain order and resources")
        ref = dict(id=original["id"], revision=original["revision"])
        quick = original["validation"]["quick"]
        assert step("plan", **ref)["ranges"][0] == dict(quick, review=[0, quick["frames"]])
        assert step("plan", **ref, mode="track", track="01")["frames"] > 0
        movie = step("review", **ref, mode="story", ranges=[[0, 29], [36, 57], [60, 110]], board=False)
        assert movie["verification"]["frames"] == 100 and movie["verification"]["cadence"] == "exact"
        assert step("locate", **ref, review=movie["review"], seconds=3)["film_frame"] == 82
        again = step("review", **ref, mode="story", ranges=[[0, 29], [36, 57], [60, 110]], board=False)
        assert all(part["reused"] for part in again["ranges"])
        print("PASS", json.dumps(movie, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument(
        "--project", type=Path, required=True, help="Self-contained v2 fixture of at least 110 frames"
    )
    args = parser.parse_args()
    run(args.workspace.resolve(), args.project.resolve())
