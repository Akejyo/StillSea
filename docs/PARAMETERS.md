# Parameter reference and verification

The registry in src/stillsea/parameters.py generates schemas/parameters.json. Defaults are reference values before song styles, scene presets, keyframes and response. Recommended values guide tuning. Legal bounds are inclusive and apply per channel for colors. Camera controls describe a single view. See [scenes](SCENES.md) and [music response](MUSIC_RESPONSE.md).

The table reports measurements from tests/integration/parameters.py on a generated song with fixed seed and camera except when testing camera controls. The test varies one control at a time. It compares state, packed constants, actual staging readback of the D3D constant buffers and three uncompressed 1080p P010 outputs per case. Changed samples counts differing Y, U and V codes between low and high, taking the smaller result when testing two times. Each frame contains 3,110,400 such samples. A default can coincide with an endpoint. Effect indicates at least one code changed. This test does not establish perceptual quality or monotonicity. Conditional settings are listed below. The local matrix JSON also records times, levels, changes relative to default, hashes and mean absolute differences.

|Parameter|Type|Default|Range|Unit|Recommended|Keyframe|Music|Interpolation|GPU slot|Frame state|Packet|GPU readback|Visual effect|Changed samples|Description|Known limitations|
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
|sky.color|color|[1.0, 1.0, 1.0]|0 to 2|linear RGB|[0.36, 1.64]|yes|no|linear light|SkyTint|yes|yes|yes|yes|2774010|Linear multiplier for sky color|Linear multiplier. Packed tints quantized to 1/127 where paired.|
|aurora.color|color|[1.0, 1.0, 1.0]|0 to 2|linear RGB|[0.36, 1.64]|yes|no|linear light|Veil|yes|yes|yes|yes|2007074|Linear multiplier for aurora color|Requires visible aurora|
|ocean.color|color|[1.0, 1.0, 1.0]|0 to 2|linear RGB|[0.36, 1.64]|yes|no|linear light|SeaTint|yes|yes|yes|yes|1128151|Linear multiplier for ocean color|Linear multiplier. Packed tints quantized to 1/127 where paired.|
|sky.zenith|color|[1.0, 1.0, 1.0]|0 to 2|linear RGB|[0.36, 1.64]|yes|no|linear light|MorphA.w|yes|yes|yes|yes|2039587|Linear multiplier for sky zenith|Linear multiplier. Packed tints quantized to 1/127 where paired.|
|sky.horizon|color|[1.0, 1.0, 1.0]|0 to 2|linear RGB|[0.36, 1.64]|yes|no|linear light|SkyTint.w|yes|yes|yes|yes|2301637|Linear multiplier for sky horizon|Linear multiplier. Packed tints quantized to 1/127 where paired.|
|sky.nebula_tint|color|[1.0, 1.0, 1.0]|0 to 2|linear RGB|[0.36, 1.64]|yes|no|linear light|MorphF.w|yes|yes|yes|yes|364377|Linear multiplier for sky nebula_tint|Linear multiplier. Packed tints quantized to 1/127 where paired.|
|moon.tint|color|[1.0, 1.0, 1.0]|0 to 2|linear RGB|[0.36, 1.64]|yes|no|linear light|Veil.w|yes|yes|yes|yes|1220367|Linear multiplier for moon tint|Requires visible moon and appropriate viewing angle|
|atmosphere.warmth|color|[1, 0.465, 0.185]|0 to 2|linear RGB|[0.36, 1.64]|yes|no|linear light|Warm|yes|yes|yes|yes|1805676|Linear multiplier for atmosphere warmth|Tested with sunrise and dawn lighting|
|sky.brightness|number|1|0 to 4|factor|[0.72, 3.28]|yes|yes|scalar|Light.x|yes|yes|yes|yes|3084326|Control sky brightness|One scene and test lighting|
|sky.stars|number|1|0 to 5|factor|[0.9, 4.1]|yes|yes|scalar|Galaxy.y|yes|yes|yes|yes|6021|Control sky stars|One scene and test lighting|
|moon.visibility|number|1|0 to 1|factor|[0.18, 0.82]|yes|no|scalar|Air.x|yes|yes|yes|yes|2513352|Control moon visibility|Requires visible moon and appropriate viewing angle|
|moon.contrast|number|1|0.4 to 1.7|factor|[0.634, 1.466]|yes|no|scalar|Air.y|yes|yes|yes|yes|1234621|Control moon contrast|Requires visible moon and appropriate viewing angle|
|atmosphere.density|number|1|0.1 to 2.2|factor|[0.478, 1.822]|yes|no|scalar|Air.z|yes|yes|yes|yes|2810544|Control atmosphere density|One scene and test lighting|
|atmosphere.dawn|number|0|0 to 1|factor|[0.18, 0.82]|yes|no|scalar|Surface.y|yes|yes|yes|yes|3093259|Control atmosphere dawn|One scene and test lighting|
|atmosphere.sunrise|number|0|0 to 1|factor|[0.18, 0.82]|yes|no|scalar|SunCtl.y|yes|yes|yes|yes|1879055|Control atmosphere sunrise|One scene and test lighting|
|aurora.intensity|number|1|0 to 2.4|factor|[0.432, 1.968]|yes|yes|scalar|Light.y|yes|yes|yes|yes|2028210|Control aurora intensity|Requires visible aurora|
|aurora.coverage|number|1|0 to 1.3|factor|[0.234, 1.066]|yes|yes|scalar|Light.z|yes|yes|yes|yes|1983552|Control aurora coverage|Requires visible aurora|
|ocean.roughness|number|1|0.1 to 2|factor|[0.442, 1.658]|yes|yes|scalar|Surface.x|yes|yes|yes|yes|1028555|Control ocean roughness|One scene and test lighting|
|sky.nebula|number|1|0 to 6|factor|[1.08, 4.92]|yes|yes|scalar|RangeCtl.w|yes|yes|yes|yes|461317|Diffuse star atlas gain|One scene and test lighting|
|moon.brightness|number|1|0 to 3|factor|[0.54, 2.46]|yes|no|scalar|Mist.w/0|yes|yes|yes|yes|1317217|Surface light|Requires visible moon and appropriate viewing angle|
|moon.scale|number|1|0.4 to 1.36|factor|[0.573, 1.187]|yes|no|scalar|Air.w|yes|yes|yes|yes|2582571|Radius relative to distance|Requires visible moon and appropriate viewing angle|
|moon.azimuth|number|11.57|-65 to 65|degrees|[-41.6, 41.6]|yes|no|scalar|Light.w/0|yes|yes|yes|yes|1884761|Horizontal bearing|Requires visible moon and appropriate viewing angle|
|moon.elevation|number|0|-28 to 48|degrees|[-14.32, 34.32]|yes|no|scalar|Light.w/1|yes|yes|yes|yes|1974658|Latitude of disk center|Requires visible moon and appropriate viewing angle|
|moon.phase|number|-0.26|-1 to 1|factor|[-0.64, 0.64]|yes|no|scalar|SeaTint.w/0|yes|yes|yes|yes|1633758|Light vector depth|Requires visible moon and appropriate viewing angle|
|moon.edge|number|1|0.2 to 3|factor|[0.704, 2.496]|yes|no|scalar|SeaTint.w/1|yes|yes|yes|yes|145827|Atmospheric limb softness|Requires visible moon and appropriate viewing angle|
|atmosphere.low|number|1|0.15 to 2.5|factor|[0.573, 2.077]|yes|no|scalar|Surface.w/0|yes|yes|yes|yes|2139417|Low ray extinction|One scene and test lighting|
|atmosphere.high|number|1|0.15 to 2.5|factor|[0.573, 2.077]|yes|no|scalar|Surface.w/1|yes|yes|yes|yes|2665187|Upper optical depth|One scene and test lighting|
|atmosphere.scattering|number|1|0.2 to 3|factor|[0.704, 2.496]|yes|no|scalar|Mist.w/1|yes|yes|yes|yes|3040394|Airlight gain|One scene and test lighting|
|atmosphere.fog|number|1|0.1 to 3|factor|[0.622, 2.478]|yes|no|scalar|Mist.yz|yes|yes|yes|yes|186748|Marine extinction|Tested with sunrise and dawn lighting|
|aurora.offset|number|0|-0.75 to 0.75|factor|[-0.48, 0.48]|yes|no|scalar|MorphA.y|yes|yes|yes|yes|2414876|Arc translation|Requires visible aurora|
|aurora.orientation|number|0|-180 to 180|degrees|[-115.2, 115.2]|yes|no|shortest angle|MorphA.z|yes|yes|yes|yes|2402213|Arc rotation|Periodic. Tested at -45, 0 and 45 degrees|
|aurora.curvature|number|0|-0.45 to 0.45|factor|[-0.288, 0.288]|yes|no|scalar|MorphB.x|yes|yes|yes|yes|2373925|Arc bend|Requires visible aurora|
|aurora.width|number|1|0.48 to 1.8|factor|[0.718, 1.562]|yes|yes|scalar|MorphB.y|yes|yes|yes|yes|2048760|Ribbon thickness|Requires visible aurora|
|aurora.distance|number|1|0.58 to 1.8|factor|[0.8, 1.58]|yes|no|scalar|MorphB.z|yes|yes|yes|yes|2387357|Scale from eye|Requires visible aurora|
|aurora.spread|number|1|0.52 to 1.8|factor|[0.75, 1.57]|yes|no|scalar|MorphC.x|yes|yes|yes|yes|2547749|Layer separation|Requires visible aurora|
|aurora.fold_scale|number|1|0.45 to 2|factor|[0.729, 1.721]|yes|no|scalar|MorphC.y|yes|yes|yes|yes|1900907|Fold spacing|Requires visible aurora|
|aurora.fold_strength|number|1|0.1 to 2|factor|[0.442, 1.658]|yes|yes|scalar|MorphC.z|yes|yes|yes|yes|2057050|Fold depth|Requires visible aurora|
|aurora.branches|number|1|0 to 1.8|factor|[0.324, 1.476]|yes|no|scalar|MorphD.x|yes|yes|yes|yes|1679307|Secondary branches|Requires visible aurora|
|aurora.fragmentation|number|0.22|0 to 1|factor|[0.18, 0.82]|yes|yes|scalar|MorphD.y|yes|yes|yes|yes|1893830|Discontinuity|Requires visible aurora|
|aurora.aperture|number|1|0.2 to 1|factor|[0.344, 0.856]|yes|no|scalar|MorphD.z|yes|yes|yes|yes|1963722|Local opening|Requires visible aurora|
|aurora.activity|number|1|0 to 2|factor|[0.36, 1.64]|yes|yes|scalar|MorphE.x|yes|yes|yes|yes|1672235|Internal displacement|Requires visible aurora|
|aurora.curl|number|0|-1 to 1|factor|[-0.64, 0.64]|yes|no|scalar|MorphE.y|yes|yes|yes|yes|1670849|Local twist|Requires visible aurora|
|aurora.withdrawal|number|0|0 to 1|factor|[0.18, 0.82]|yes|no|scalar|MorphE.z|yes|yes|yes|yes|1983552|Erosion and retreat|Requires visible aurora|
|aurora.flow_speed|number|1|0 to 2|factor|[0.36, 1.64]|yes|no|integrated|MorphF.x|yes|yes|yes|yes|1970265|Integrated material flow|Integrated over time. Tested at 12 and 23 seconds|
|aurora.drift_speed|number|1|0 to 3|factor|[0.54, 2.46]|yes|no|integrated|MorphA.yz|yes|yes|yes|yes|1064620|Integrated slow drift|Integrated over time. Tested at 12 and 23 seconds|
|ocean.wave_strength|number|1|0 to 2|factor|[0.36, 1.64]|yes|yes|scalar|WaveB.w|yes|yes|yes|yes|995479|Natural wave amplitude|One scene and test lighting|
|ocean.wave_speed|number|1|0 to 2|factor|[0.36, 1.64]|yes|no|integrated|WaveA.w|yes|yes|yes|yes|916659|Integrated sea clock|Integrated over time. Tested at 12 and 23 seconds|
|ocean.reflection_strength|number|1|0 to 2|factor|[0.36, 1.64]|yes|yes|scalar|Optics.w|yes|yes|yes|yes|1138283|Near reflection gain|One scene and test lighting|
|ocean.disturbance|number|1|0.1 to 2|factor|[0.442, 1.658]|yes|yes|scalar|Scatter.w|yes|yes|yes|yes|975352|Reflection normal slope|One scene and test lighting|
|ocean.glints|number|1|0 to 2|factor|[0.36, 1.64]|yes|yes|scalar|SunCtl.w|yes|yes|yes|yes|542154|Bright reflection gain|One scene and test lighting|
|ocean.moon_reflection|number|1|0 to 2|factor|[0.36, 1.64]|yes|no|scalar|Warm.w/0|yes|yes|yes|yes|969270|Lunar reflection multiplier|Requires visible moon and appropriate viewing angle|
|ocean.aurora_reflection|number|1|0 to 2|factor|[0.36, 1.64]|yes|no|scalar|Warm.w/1|yes|yes|yes|yes|667589|Polar reflection multiplier|Requires visible aurora|
|ocean.music|number|1|0 to 2|factor|[0.36, 1.64]|yes|no|scalar|Surface.z|yes|yes|yes|yes|609539|Swell event response|Needs active music. Tested at 3 and 12 seconds|
|camera.height|number|1.1|0.5 to 2.6|m|[0.878, 2.222]|yes|no|scalar|Glint.w/0|yes|yes|yes|yes|1076617|Eye height|One scene and test lighting|
|camera.pitch|number|8|-12 to 28|degrees|[-4.8, 20.8]|yes|no|scalar|Galaxy.w|yes|yes|yes|yes|3087334|Positive looks upward|One scene and test lighting|
|camera.fov|number|90|55 to 112|degrees|[65.26, 101.74]|yes|no|scalar|Glint.w/1|yes|yes|yes|yes|3058073|Horizontal field of view|One scene and test lighting|
|post.exposure|number|0|-3 to 3|EV|[-1.92, 1.92]|yes|yes|scalar|world.x|yes|yes|yes|yes|3106872|Background exposure before display transfer|One scene and test lighting|
|post.contrast|number|1|0.65 to 1.5|factor|[0.803, 1.347]|yes|no|scalar|MorphB.w|yes|yes|yes|yes|3104568|Tone exponent|One scene and test lighting|
|post.saturation|number|1|0 to 2|factor|[0.36, 1.64]|yes|yes|scalar|MorphC.w|yes|yes|yes|yes|2876825|Display chroma|One scene and test lighting|
|post.highlights|number|1|0.45 to 1.75|factor|[0.684, 1.516]|yes|no|scalar|MorphD.w|yes|yes|yes|yes|721199|Highlight gain|Tested with sunrise and dawn lighting|
|post.temperature|number|0|-1 to 1|factor|[-0.64, 0.64]|yes|no|scalar|MorphE.w|yes|yes|yes|yes|2716415|Warm versus cool balance|One scene and test lighting|
