import struct
from functools import partial

from stillsea.paths import write

from .compose import Page


class Layout(Page):
    def line(self, role, *args):
        k = 0
        if self.section == "Playlist" and self.auto:
            if role == "number":
                self.group = getattr(self, "group", 0) + 1
            k = getattr(self, "group", 0)
        elif self.section == "Playlist" and len(self.items) >= 3:
            k = 1 + (len(self.items) - 3) // 4
        if self.section == "Album":
            k = 1 if role == "title" else 2
        self.img.part = k
        super().line(role, *args)


def generate(dest, width, rows, cfg):
    dest.mkdir(parents=True, exist_ok=True)
    if not cfg["typography"]:
        (dest / "plates.bin").write_bytes(struct.pack("<4I5B", 0, 0, 1, 1, 0, 0, 0, 0, 0))
        return {}
    text = {k.title(): cfg[k] for k in ("title", "subtitle", "ending", "translation")}
    text["Credit"] = "Visuals by " + cfg["artist"]
    page = partial(Layout, width=width, tracks=rows, text=text)
    text["auto"] = bool(cfg.get("v2"))

    def pages():
        yield page("Title", "B", "01")
        if cfg.get("v2"):
            for i in range(cfg["pages"]):
                yield page("Playlist", "B", "01", str(i + 1), tracks=rows[i * 8 : i * 8 + 8])
        else:
            yield page("Playlist", "B", "01")
        for r in rows:
            bg = (
                r["id"]
                if not cfg.get("v2")
                else ("07" if r.get("bright", r["style"] in ("daylight", "dawn")) else "05")
            )
            yield page("Album", "C", bg, r["id"], r)
        if not cfg.get("v2") or cfg["ending"]:
            yield page("Ending", "A", "End", "End")
        if cfg["artist"]:
            yield page("Credits", "", "Black")

    result = {}
    pack = dest / "plates.bin"
    with pack.with_suffix(".part").open("wb") as f:
        f.write(struct.pack("<4I5B", 0, 0, 1, 1, 0, 0, 0, 0, 0))
        for i, item in enumerate(pages(), 1):
            name = item.id
            getattr(item, item.section.lower())()

            rgba = item.img.rgba
            box = rgba.getbbox()
            assert box is not None
            a = rgba.crop(box)
            mask = item.img.mask.crop(box)
            png = dest / (name + ".png")
            a.save(png, compress_level=4)
            mask.save(dest / (name + ".groups.png"))
            f.write(struct.pack("<4I", *box[:2], *a.size))
            f.write(a.tobytes())
            f.write(mask.tobytes())
            result[name] = dict(index=i, ev=item.ev, xy=box[:2], size=a.size, items=item.items)
            item.img = None
    pack.with_suffix(".part").replace(pack)
    write(dest / "layers.json", result)
    return result
