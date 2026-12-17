"""Resolve local section files and named presets into one checked project."""

from .parameters import REG, value
from .paths import ROOT, read
from .project import check, number, string

CURVES = ["hold", "linear", "smoothstep", "smootherstep", "ease-in", "ease-out", "ease-in-out"]
SOURCES = [
    "rms",
    "sub",
    "bass",
    "mid",
    "high",
    "flux",
    "short_energy",
    "long_energy",
    "onsets",
    "melody",
    "timbre",
    "galaxy",
]
SECTIONS = {"scene": "scenes", "direction": "directions", "music_response": "responses"}
PLAY = {"m4a_timing", "tracks", "directory", "gap", "fade_in", "fade_out", "trim_db", "style", "transition"}


def presets():
    return {
        k: sorted(p.stem for p in (ROOT / "presets" / folder).glob("*.json"))
        for k, folder in SECTIONS.items()
    }


def section(x, base, name, stack, dependencies):
    if isinstance(x, str) and x.lower().endswith(".json"):
        f = (base / x).resolve()
        if f in stack:
            raise ValueError(name + ": cyclic file reference " + str(f))
        if not f.is_file():
            raise ValueError(name + ": missing " + str(f))
        dependencies.append(str(f))
        return section(read(f), f.parent, name, stack + [f], dependencies)
    if isinstance(x, str) and name in SECTIONS:
        x = {"preset": x}
    if isinstance(x, bool) and name == "typography":
        x = {"enabled": x}
    if not isinstance(x, dict):
        raise ValueError(name + ": expected object or local JSON")
    if name == "playlist":
        check(x, PLAY, name)
        if "directory" in x:
            x["directory"] = str(base / string(x["directory"], "playlist.directory"))
        if isinstance(x.get("tracks"), list):
            for i, r in enumerate(x["tracks"]):
                for k in ("file", "cover"):
                    if isinstance(r, dict) and k in r:
                        r[k] = str(base / string(r[k], f"playlist.tracks[{i}]." + k))
    if name == "scene" and "textures" in x:
        check(x["textures"], {"moon", "stars"}, name + ".textures")
        x["textures"] = {k: str(base / string(v, "scene.textures." + k)) for k, v in x["textures"].items()}
    return x


def flat(scene):
    out = {}
    groups = {k.split(".")[0] for k in REG}
    check(scene, groups | {"preset", "textures"}, "scene")
    for k, group in scene.items():
        if k not in groups:
            continue
        if not isinstance(group, dict):
            raise ValueError("scene." + k + ": expected object")
        for f, v in group.items():
            name = k + "." + f
            out[name] = value(name, v, "scene." + name)
    return out


def expand(name, obj):
    if "preset" not in obj:
        return {}
    key = string(obj["preset"], name + ".preset")
    if key not in presets()[name]:
        raise ValueError(name + ".preset: unknown " + key)
    return read(ROOT / "presets" / SECTIONS[name] / (key + ".json"))


def boolean(x, path):
    if type(x) != bool:
        raise ValueError(path + ": expected boolean")
    return x


def normalize(spec, path):
    deps = []

    def take(k, default):
        return section(spec.pop(k, default), path.parent, k, [path], deps)

    if "playlist" in spec:
        pl = take("playlist", {})
        if "tracks" in spec or "directory" in spec:
            raise ValueError("playlist: duplicate input mode")
        spec = {**pl, **spec}
    scene = take("scene", "moonlit-sea")
    preset = expand("scene", scene)
    if "textures" in scene:
        if "textures" in spec:
            raise ValueError("scene.textures: duplicate texture declaration")
        spec["textures"] = scene["textures"]
    base = {**flat(preset.get("scene", {})), **flat(scene)}
    typ = take("typography", False)
    check(typ, {"enabled", "playlist_page", "subtitle", "ending", "translation", "credit"}, "typography")
    spec["typography"] = boolean(typ.pop("enabled", True), "typography.enabled")
    if "credit" in typ:
        typ["artist"] = typ.pop("credit")
    spec.update(typ)
    out = take("output", {})
    check(out, {"profile", "segment_seconds"}, "output")
    if out.get("profile", "preview") not in ("preview", "final"):
        raise ValueError("output.profile")
    if "segment_seconds" in out and (
        type(out["segment_seconds"]) != int or not 1 <= out["segment_seconds"] <= 3600
    ):
        raise ValueError("output.segment_seconds")
    d = take("direction", {})
    d = {**expand("direction", d), **d}
    check(d, {"preset", "keyframes", "seed"}, "direction")
    if type(d.setdefault("seed", 42)) != int or not 0 <= d["seed"] <= 2**31 - 1:
        raise ValueError("direction.seed")
    if not isinstance(d.setdefault("keyframes", []), list):
        raise ValueError("direction.keyframes")
    for i, k in enumerate(d["keyframes"]):
        where = f"direction.keyframes[{i}]"
        check(k, {"at", "values", "curve"}, where)
        if k.setdefault("curve", "smootherstep") not in CURVES:
            raise ValueError(where + ".curve")
        if not isinstance(k.get("values"), dict) or not k["values"]:
            raise ValueError(where + ".values")
        k["values"] = {n: value(n, x, where + ".values." + n) for n, x in k["values"].items()}
        check(k.get("at"), {"track", "progress", "seconds", "from_end"}, where + ".at")
    m = take("music_response", {})
    m = {
        **expand("music_response", {"preset": preset.get("response", "balanced")}),
        **expand("music_response", m),
        **m,
    }
    check(m, {"preset", "enabled", "strength", "mappings"}, "music_response")
    boolean(m.setdefault("enabled", True), "music_response.enabled")
    number(m.setdefault("strength", 0.6), "music_response.strength", 0, 2)
    if not isinstance(m.setdefault("mappings", []), list):
        raise ValueError("music_response.mappings")
    for i, row in enumerate(m["mappings"]):
        at = f"music_response.mappings[{i}]"
        check(
            row,
            {
                "enabled",
                "source",
                "target",
                "mode",
                "amount",
                "attack",
                "release",
                "threshold",
                "lookahead",
                "min",
                "max",
            },
            at,
        )
        if row.get("source") not in SOURCES:
            raise ValueError(at + ".source")
        target = string(row.get("target"), at + ".target")
        if not REG.get(target, {}).get("music"):
            raise ValueError(at + ".target")
        if row.setdefault("mode", "add") not in ["add", "multiply"]:
            raise ValueError(at + ".mode")
        boolean(row.setdefault("enabled", True), at + ".enabled")
        for k, default, lo, hi in [
            ("attack", 0.25, 0, 60),
            ("release", 2, 0, 120),
            ("threshold", 0, 0, 1),
            ("lookahead", 0, 0, 60),
            ("amount", 0.1, -4, 4),
        ]:
            number(row.setdefault(k, default), at + "." + k, lo, hi)
        for k, bound in [("min", "minimum"), ("max", "maximum")]:
            value(target, row.setdefault(k, REG[target][bound]), at + "." + k)
        if row["max"] < row["min"]:
            raise ValueError(at + ".max")
    edits = spec.pop("occurrence_edits", [])
    if not isinstance(edits, list):
        raise ValueError("occurrence_edits: expected array")
    for i, edit in enumerate(edits):
        at = f"occurrence_edits[{i}]"
        check(edit, {"track", "aurora_factor", "edge_seconds"}, at)
        string(edit.get("track"), at + ".track")
        number(edit.get("aurora_factor"), at + ".aurora_factor", 0, 1)
        number(edit.setdefault("edge_seconds", 0.5), at + ".edge_seconds", 0.001, 86400)
    return spec, dict(
        **({"occurrence_edits": edits} if edits else {}),
        base=base,
        scene=scene.get("preset", "custom"),
        direction=d,
        music_response=m,
        output=out,
        dependencies=deps,
    )
