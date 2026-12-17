# Moonlit sea

One D3D11 scene combines a sky dome, lunar shading, aurora field, atmospheric scattering and a procedural ocean. Use [preset names](PRESETS.md) to change the initial lighting. The [registry and evidence](PARAMETERS.md) list the continuous controls, camera limits and supported modulation targets.

~~~json
{"preset":"emerald-aurora",
 "sky":{"stars":1.15},"moon":{"visibility":0},
 "aurora":{"color":"#63EBC2","flow_speed":0.7},
 "ocean":{"roughness":1.1,"wave_strength":0.85,"wave_speed":0.72,"reflection_strength":1.18}}
~~~

Use this as scene.json. For an unchanging test remove any direction cues on the same fields and set music_response to off. Turn down aurora.intensity to zero to remove its light. Set moon.visibility to zero to remove the moon and its water contribution. Keep the object visible and set ocean.moon_reflection or ocean.aurora_reflection to zero to suppress only its reflection. Wave speed sets the rate of time passage and wave strength affects relief. Glints and disturbance tune the reflection breakup. The ocean is analytical. It has no fluid solver.

Colors are multipliers. A #RRGGBB string is decoded from sRGB to linear light. A three-number array is linear RGB, with 1 neutral and 2 the per-channel ceiling. Use an array to boost a channel. Keep post.exposure modest when changing several multipliers. Orientation is cyclic. Facing away from a source can remove its effect from view. Warmth needs directional scattering. Fog stays coupled to the horizon model. Small changes can vanish in packed constants, output quantization or saturated highlights.

The optional textures object has moon and stars file paths. Use it in scene or at the project root once. See [asset conventions](ASSETS.md). No network access is required for rendering. The optional Astronomical pack is installed separately before rendering. See [asset installation](ASSETS.md). Meteors and ambience remain disabled.
