import math


def controls(c, light):
    rad = math.radians
    low, high = c["normal_start_m"], c["normal_end_m"]
    if not 0 <= low < high or min(c["night_extinction"], c["morning_extinction"], c["fog_start_m"]) < 0:
        raise ValueError("distance or extinction")
    if (
        min(
            c[k]
            for k in (
                "elevation_deg",
                "grazing_deg",
                "width_deg",
                "height_deg",
                "footprint_scale",
                "ripple_filter",
                "reflection_width",
            )
        )
        <= 0
    ):
        raise ValueError("width")
    if not 0 <= c["f0"] <= 1 or len(c["sun_color"]) != 3:
        raise ValueError("optics")
    return [
        [c["fog_start_m"], c["night_extinction"], c["morning_extinction"]],
        [math.sin(rad(c["elevation_deg"])), low, high],
        [c["f0"], math.sin(rad(c["grazing_deg"])), c["footprint_scale"]],
        [rad(c["azimuth_deg"]), rad(c["width_deg"]), rad(c["height_deg"])],
        c["sun_color"],
        [c["sun_power"], light, math.tan(rad(c["haze_sample_deg"]))],
        [c["reflection_width"], c["reflection_gain"], c["ripple_filter"]],
    ]
