"""Layout in reference units. Only type is supersampled. All raster sources are local."""

import math
import os
from functools import lru_cache
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageColor, ImageDraw, ImageFont

from stillsea.paths import ROOT, read

C = read(ROOT / "presets/bbca.json")
F = {**C["Fonts"], "cjk": dict(System=True, File="msyh.ttc", Index=0, FontWeight=400)}
H = C["Reference"][1]


def font_path(key):
    desc = F[key]
    return (Path(os.environ["WINDIR"]) / "Fonts" if desc["System"] else ROOT / "assets/fonts") / desc[
        "File"
    ]


@lru_cache(None)
def select_face(key, ch):
    for choice in (key, "jp" if ord(ch) > 255 else "roman", "gothic", "cjk", "roman"):
        if font_path(choice).is_file() and ord(ch) in cmap(choice):
            return choice
    raise ValueError(("missing glyph", key, ch))


@lru_cache(None)
def cmap(key):
    with TTFont(font_path(key), fontNumber=F[key]["Index"]) as f:
        return set(f.getBestCmap())


@lru_cache(100)
def font(key, px):
    desc = F[key]
    face = ImageFont.truetype(
        str(font_path(key)), px, index=desc["Index"], layout_engine=ImageFont.Layout.BASIC
    )
    try:
        axes = face.get_variation_axes()
    except OSError:
        axes = []
    if axes:
        face.set_variation_by_axes(
            [desc["FontWeight"] if a["name"] == b"Weight" else a["default"] for a in axes]
        )
    return face


class Canvas:
    def __init__(self, w, h):
        self.rgba = Image.new("RGBA", (w, h))
        self.mask = Image.new("L", self.rgba.size)
        self.part = 0

    def paste(self, source, box, alpha=None):
        if isinstance(source, str):
            patch = Image.new("RGBA", alpha.size, ImageColor.getrgb(source) + (255,))
            patch.putalpha(alpha)
        else:
            patch = source.convert("RGBA")
        self.rgba.paste(patch, box[:2])
        self.mask.paste(self.part, (box[0], box[1], box[0] + patch.width, box[1] + patch.height))


def overlap(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > 0 and min(a[3], b[3]) - max(a[1], b[1]) > 0


class Page:
    def scaled(self, val):
        return round(val * self.ratio)

    def __init__(self, section, opt, bg, tag="", row=None, *, width, tracks, text):
        self.width = width
        self.height = width * 9 // 16
        self.rows = tracks
        self.text = text
        self.ratio = self.height / H
        self.auto = text.get("auto", False)
        self.section = section
        self.opt = opt
        self.id = "-".join(filter(None, [section, tag, opt]))
        self.spec = C[section][opt] if opt else C[section]
        self.row = row
        self.center = self.spec["Position"]
        self.steps = self.spec.get("ElementSpacing", [])
        self.bg = bg
        self.morning = bg in ["07", "08"]
        self.ev = self.spec["BackgroundExposure"] + (C["AlbumExposure"][bg] if section == "Album" else 0)
        default = "Day" if bg == "Day" else ("Morning" if self.morning else "Night")
        self.pal = C["Palettes"][self.spec.get("Palette", default)]
        self.img = Canvas(width, self.height)
        self.items = []

    def record(self, role, box, **data):
        if not (0 <= box[0] < box[2] <= self.width and 0 <= box[1] < box[3] <= self.height):
            raise ValueError((self.id, role, box))
        for i in self.items:
            if overlap(box, i["box"]):
                raise ValueError(("overlap", self.id, role, box, i))
        self.items.append(dict(role=role, box=box, **data))

    def line(self, role, txt, x, y):
        if not txt.strip():
            return
        if self.auto:
            txt = txt[:180].strip()
        typ = self.spec["Elements"][role]
        col = self.pal[typ["TextColor"]]
        small = self.ratio * C["Supersample"]
        vert = typ.get("Vertical", False)
        glyphs = []
        cursor = 0
        families = {}
        prev = None
        for ch in txt:
            jp = ord(ch) > 255 and "Japanese" in typ
            key = typ["Japanese"] if jp else typ["FontFamily"]
            key = select_face(key, ch)
            sz = typ["JPSize"] if jp else typ["FontSize"]
            px = round(sz * small)
            ft = font(key, px)
            families[key] = self.scaled(sz)
            track = typ["JPTracking"] if jp and "JPTracking" in typ else typ["LetterSpacing"]
            if vert:
                glyphs.append((ft, ch, 0, cursor))
                cursor += px * (1 + track)
            else:
                if prev and prev[0] == key:
                    cursor += ft.getlength(prev[1] + ch) - ft.getlength(prev[1]) - ft.getlength(ch)
                glyphs.append((ft, ch, cursor, 0))
                cursor += ft.getlength(ch) + px * track
            prev = key, ch
        if self.auto:
            # Fit in reference units before allocating a supersampled glyph mask.
            limit = {
                "Playlist": 420 if role in ("heading", "subtitle", "title", "artist") else 57,
                "Album": 255 if role == "title" else 355,
            }.get(self.section, 560 if vert else 1540)
            if role in ("duration", "index"):
                limit = 160
            limit *= small
            if cursor > limit:
                k = max(0.68, limit / cursor)
                if cursor * k > limit:
                    end = next(
                        (i for i, (_, _, u, v) in enumerate(glyphs) if (u + v + px * 2) * k >= limit),
                        len(glyphs) - 1,
                    )
                    return (
                        self.line(role, txt[: max(1, end)].rstrip() + "…", x, y)
                        if end < len(txt) - 1
                        else self.line(role, txt[:-2] + "…", x, y)
                    )
                glyphs = [
                    (ft.font_variant(size=max(1, round(ft.size * k))), ch, u * k, v * k)
                    for ft, ch, u, v in glyphs
                ]
                cursor *= k
        pad = math.ceil(2 * max(f.size for f, *_ in glyphs))
        mask = Image.new(
            "L", (2 * pad + math.ceil(0 if vert else cursor), 2 * pad + math.ceil(cursor if vert else 0))
        )
        d = ImageDraw.Draw(mask)
        for ft, ch, u, v in glyphs:
            if vert:
                d.text((pad, pad + round(v)), ch, fill=255, font=ft, anchor="mm")
            else:
                d.text((pad + round(u), pad), ch, fill=255, font=ft, anchor="ls")
        if self.auto and not mask.getbbox():
            return
        mask = mask.crop(mask.getbbox())
        mw, mh = [max(1, round(n / C["Supersample"])) for n in mask.size]
        # Keep the Japanese full stop on the line, optically outside the centered title.
        hang = self.scaled(typ["FontSize"] * 0.21) if txt.endswith("。") else 0
        left = self.scaled(x) - {"center": mw // 2 - hang, "left": 0, "right": mw}[typ["Alignment"]]
        top = self.scaled(y) - mh // 2
        pad = 4 * C["Supersample"]
        smooth = Image.new("L", (mask.width + pad * 2, mask.height + pad * 2))
        smooth.paste(mask, (pad, pad))
        mask = smooth.resize((mw + 8, mh + 8), Image.Resampling.LANCZOS)
        self.record(role, [left, top, left + mw, top + mh], text=txt, fonts=families, color=col)
        self.img.paste(col, (left - 4, top - 4, left + mw + 4, top + mh + 4), mask)

    def title(self):
        x, y = self.center
        self.line("title", self.text["Title"], x, y)
        if self.steps:
            self.line("subtitle", self.text["Subtitle"], x, y + self.steps[0])

    def playlist(self):
        x, y = self.center
        cols = [x + c for c in self.spec["Columns"]]
        if self.opt != "C":
            self.line("heading", self.text["Title"], x, y)
        if self.opt == "A":
            y += self.steps[0]
        if self.opt == "B":
            self.line("subtitle", self.text["Subtitle"], x, y + self.steps[0])
            self.line("index", "TRACKLIST", x, y + self.steps[1])
            y += self.steps[2]
        for j, r in enumerate(self.rows):
            v = y + j * self.spec["LineSpacing"]
            self.line("number", r["id"], cols[0], v)
            self.line("title", r["title"], cols[1], v)
            if self.opt == "A":
                self.line("artist", r["artist"], cols[2], v)
            if self.opt == "B":
                m, s = divmod(round(r["seconds"]), 60)
                self.line("artist", r["artist"], cols[1], v + self.steps[3])
                self.line("duration", f"{m}:{s:02d}", cols[2], v)

    def album(self):
        r = self.row
        x, y = self.center
        if self.morning:
            y += self.spec["MorningShift"]
        size = self.spec["CoverSize"] * H
        n = self.scaled(size)
        x0 = self.scaled(x) - n // 2
        y0 = self.scaled(y) - n // 2
        im = Image.open(Path(r["cover"])).convert("RGB")
        if im.width != im.height:
            raise ValueError("Use a square cover")
        self.img.paste(im.resize((n, n), Image.Resampling.LANCZOS), (x0, y0))
        self.record("cover", [x0, y0, x0 + n, y0 + n], src=r["cover"], px=n)
        steps = list(self.steps)
        if self.opt in ["A", "D"]:
            self.line("number", self.spec["NumberFormat"].format(**r), x, y - size / 2 + steps.pop(0))
        left = x - size / 2 if self.opt == "C" else x
        y += size / 2
        if self.opt == "C":
            self.line("number", self.spec["NumberFormat"].format(**r), x + size / 2, y + steps[0])
        for key, gap in zip(["title", "artist", "album"], steps):
            y += gap
            if key == "album" and r[key] == r["title"]:
                continue
            self.line(key, r[key], left, y)

    def ending(self):
        x, y = self.center
        self.line("title", self.text["Ending"], x, y)
        if self.steps:
            self.line("subtitle", self.text["Translation"], x, y + self.steps[0])

    def credits(self):
        self.line("credit", self.text["Credit"], *self.center)
