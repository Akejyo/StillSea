"""Single public parameter catalogue. Bindings name scene vectors or post fields."""

import re

from .project import number

REG = {}


def define(name, default, lo, hi, slot, desc, unit="factor", music=False, world=None):
    color = isinstance(default, list)
    interpolation = (
        "linear light"
        if color
        else (
            "integrated"
            if name.endswith("speed")
            else ("shortest angle" if name == "aurora.orientation" else "scalar")
        )
    )
    REG[name] = dict(
        type="color" if color else "number",
        default=default,
        minimum=lo,
        maximum=hi,
        unit="linear RGB" if color else unit,
        recommended=[round(lo + 0.18 * (hi - lo), 3), round(lo + 0.82 * (hi - lo), 3)],
        keyframe=True,
        music=music,
        interpolation=interpolation,
        slot=slot,
        description=desc,
        world=world,
    )


neutral = [1.0, 1.0, 1.0]
for name, slot, field in [
    ("sky.color", "SkyTint", "SkyColor"),
    ("aurora.color", "Veil", "AuroraColor"),
    ("ocean.color", "SeaTint", "OceanColor"),
    ("sky.zenith", "MorphA.w", None),
    ("sky.horizon", "SkyTint.w", None),
    ("sky.nebula_tint", "MorphF.w", None),
    ("moon.tint", "Veil.w", None),
    ("atmosphere.warmth", "Warm", None),
]:
    define(
        name,
        neutral if slot != "Warm" else [1, 0.465, 0.185],
        0,
        2,
        slot,
        "Linear multiplier for " + name.replace(".", " "),
        world=field,
    )
for name, d, lo, hi, slot, field in [
    ("sky.brightness", 1, 0, 4, "Light.x", "SkyBrightness"),
    ("sky.stars", 1, 0, 5, "Galaxy.y", "StarIntensity"),
    ("moon.visibility", 1, 0, 1, "Air.x", "MoonVisibility"),
    ("moon.contrast", 1, 0.4, 1.7, "Air.y", "MoonContrast"),
    ("atmosphere.density", 1, 0.1, 2.2, "Air.z", "AtmosphereDensity"),
    ("atmosphere.dawn", 0, 0, 1, "Surface.y", "DawnProgress"),
    ("atmosphere.sunrise", 0, 0, 1, "SunCtl.y", "Sunrise"),
    ("aurora.intensity", 1, 0, 2.4, "Light.y", "AuroraIntensity"),
    ("aurora.coverage", 1, 0, 1.3, "Light.z", "AuroraCoverage"),
    ("ocean.roughness", 1, 0.1, 2, "Surface.x", "OceanRoughness"),
]:
    define(
        name,
        d,
        lo,
        hi,
        slot,
        "Control " + name.replace(".", " "),
        music=name
        in ("sky.brightness", "sky.stars", "aurora.intensity", "aurora.coverage", "ocean.roughness"),
        world=field,
    )
for name, d, lo, hi, slot, desc in [
    ("sky.nebula", 1, 0, 6, "RangeCtl.w", "Diffuse star atlas gain"),
    ("moon.brightness", 1, 0, 3, "Mist.w/0", "Surface light"),
    ("moon.scale", 1, 0.4, 1.36, "Air.w", "Radius relative to distance"),
    ("moon.azimuth", 11.57, -65, 65, "Light.w/0", "Horizontal bearing"),
    ("moon.elevation", 0, -28, 48, "Light.w/1", "Latitude of disk center"),
    ("moon.phase", -0.26, -1, 1, "SeaTint.w/0", "Light vector depth"),
    ("moon.edge", 1, 0.2, 3, "SeaTint.w/1", "Atmospheric limb softness"),
    ("atmosphere.low", 1, 0.15, 2.5, "Surface.w/0", "Low ray extinction"),
    ("atmosphere.high", 1, 0.15, 2.5, "Surface.w/1", "Upper optical depth"),
    ("atmosphere.scattering", 1, 0.2, 3, "Mist.w/1", "Airlight gain"),
    ("atmosphere.fog", 1, 0.1, 3, "Mist.yz", "Marine extinction"),
    ("aurora.offset", 0, -0.75, 0.75, "MorphA.y", "Arc translation"),
    ("aurora.orientation", 0, -180, 180, "MorphA.z", "Arc rotation"),
    ("aurora.curvature", 0, -0.45, 0.45, "MorphB.x", "Arc bend"),
    ("aurora.width", 1, 0.48, 1.8, "MorphB.y", "Ribbon thickness"),
    ("aurora.distance", 1, 0.58, 1.8, "MorphB.z", "Scale from eye"),
    ("aurora.spread", 1, 0.52, 1.8, "MorphC.x", "Layer separation"),
    ("aurora.fold_scale", 1, 0.45, 2, "MorphC.y", "Fold spacing"),
    ("aurora.fold_strength", 1, 0.1, 2, "MorphC.z", "Fold depth"),
    ("aurora.branches", 1, 0, 1.8, "MorphD.x", "Secondary branches"),
    ("aurora.fragmentation", 0.22, 0, 1, "MorphD.y", "Discontinuity"),
    ("aurora.aperture", 1, 0.2, 1, "MorphD.z", "Local opening"),
    ("aurora.activity", 1, 0, 2, "MorphE.x", "Internal displacement"),
    ("aurora.curl", 0, -1, 1, "MorphE.y", "Local twist"),
    ("aurora.withdrawal", 0, 0, 1, "MorphE.z", "Erosion and retreat"),
    ("aurora.flow_speed", 1, 0, 2, "MorphF.x", "Integrated material flow"),
    ("aurora.drift_speed", 1, 0, 3, "MorphA.yz", "Integrated slow drift"),
    ("ocean.wave_strength", 1, 0, 2, "WaveB.w", "Natural wave amplitude"),
    ("ocean.wave_speed", 1, 0, 2, "WaveA.w", "Integrated sea clock"),
    ("ocean.reflection_strength", 1, 0, 2, "Optics.w", "Near reflection gain"),
    ("ocean.disturbance", 1, 0.1, 2, "Scatter.w", "Reflection normal slope"),
    ("ocean.glints", 1, 0, 2, "SunCtl.w", "Bright reflection gain"),
    ("ocean.moon_reflection", 1, 0, 2, "Warm.w/0", "Lunar reflection multiplier"),
    ("ocean.aurora_reflection", 1, 0, 2, "Warm.w/1", "Polar reflection multiplier"),
    ("ocean.music", 1, 0, 2, "Surface.z", "Swell event response"),
    ("camera.height", 1.1, 0.5, 2.6, "Glint.w/0", "Eye height"),
    ("camera.pitch", 8, -12, 28, "Galaxy.w", "Positive looks upward"),
    ("camera.fov", 90, 55, 112, "Glint.w/1", "Horizontal field of view"),
    ("post.exposure", 0, -3, 3, "world.x", "Background exposure before display transfer"),
    ("post.contrast", 1, 0.65, 1.5, "MorphB.w", "Tone exponent"),
    ("post.saturation", 1, 0, 2, "MorphC.w", "Display chroma"),
    ("post.highlights", 1, 0.45, 1.75, "MorphD.w", "Highlight gain"),
    ("post.temperature", 0, -1, 1, "MorphE.w", "Warm versus cool balance"),
]:
    unit = (
        "degrees"
        if name.split(".")[-1] in ("orientation", "azimuth", "elevation", "pitch", "fov")
        else {"camera.height": "m", "post.exposure": "EV"}.get(name, "factor")
    )
    define(
        name,
        d,
        lo,
        hi,
        slot,
        desc,
        unit,
        name
        in (
            "sky.nebula",
            "aurora.activity",
            "aurora.width",
            "aurora.fold_strength",
            "aurora.fragmentation",
            "ocean.wave_strength",
            "ocean.reflection_strength",
            "ocean.disturbance",
            "ocean.glints",
            "post.exposure",
            "post.saturation",
        ),
    )


def value(name, x, path):
    if name not in REG:
        raise ValueError(path + ": unknown parameter")
    r = REG[name]
    if r["type"] == "color":
        if isinstance(x, str) and re.fullmatch("#[a-fA-F0-9]{6}", x):
            return [
                v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
                for v in (i / 255 for i in bytes.fromhex(x[1:]))
            ]
        if not isinstance(x, list) or len(x) != 3:
            raise ValueError(path + ": expected #RRGGBB or 3 linear gains")
        return [number(i, path, 0, 2) for i in x]
    return number(x, path, r["minimum"], r["maximum"])
