"""Explicit official HTTPS or manual import. Interrupted transfers restart cleanly."""

import http.client
import tempfile
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

from .verification import good, space, verify


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("NASA redirected this file. Check the source and use assets import.")


def official(url):
    parsed = urlsplit(url)
    if (parsed.scheme, parsed.netloc) != ("https", "assets.science.nasa.gov") or not parsed.path.startswith(
        "/content/dam/science/cds/svs/"
    ):
        raise ValueError("Untrusted asset URL")
    return urllib.request.build_opener(NoRedirect()).open(url, timeout=60)


def acquire(folder, items, source=None, report=print):
    folder.mkdir(parents=True, exist_ok=True)
    if source is not None:
        source = Path(source).resolve()
        for item in items:
            verify(source / item["name"], item)
    missing = [i for i in items if not good(folder / i["name"], i)]
    if missing:
        space(folder, sum(i["bytes"] for i in missing))
    for item in missing:
        name = item["name"]
        dest = folder / name
        for attempt in range(1, 4):
            tmp = None
            try:
                with (source / name).open("rb") if source else official(item["url"]) as stream:
                    with tempfile.NamedTemporaryFile(dir=folder, delete=False, suffix=".part") as out:
                        tmp = Path(out.name)
                        count = 0
                        while data := stream.read(1024**2):
                            count += len(data)
                            if count > item["bytes"]:
                                raise ValueError(f"Oversized download: {name}")
                            out.write(data)
                            report(f"{name} {100 * count // item['bytes']}%")
                verify(tmp, item)
                tmp.replace(dest)
                break
            except (OSError, http.client.HTTPException, ValueError) as exc:
                if source or attempt == 3:
                    raise ValueError(f"{name}: {exc}. Retry or use assets import --from DIR") from exc
                report(f"{name} failed ({exc}), retrying")
                time.sleep(attempt)
            finally:
                if tmp:
                    tmp.unlink(missing_ok=True)
    return [i["name"] for i in missing]
