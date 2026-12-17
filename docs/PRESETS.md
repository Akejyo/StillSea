# Preset library

|Scene|Starting point|
|---|---|
|moonlit-sea|Base world with automatic song styles|
|still-night|Restrained light, quieter motion|
|emerald-aurora|Green curtains and stronger reflections|
|silver-dream|Pale lunar and cool violet tones|
|deep-space|Emphasis on distant stars and nebula|
|before-sunrise|Warm low sky and a softening night|

Use direction night-to-dawn for eight normalized stops from night to daybreak. Choose off, subtle, balanced or expressive to override the response attached to a scene. A row style in presets/styles.json is a separate automatic environment target. It can share a name with a scene. A scene's explicit fields take precedence.

## Adding presets

Copy a JSON file in presets/scenes to a new lowercase name. Keep its scene object and response name. For a timeline use presets/directions and store seed and keyframes directly. For music use presets/responses and supply strength and mappings. Prefer a local project section file for experiments. Run python scripts/schemas.py, then presets --json, validate, inspect and storyboard on a project using the new name. Test an early and late frame and compare with music off. Confirm the targets and numerical ranges against [parameters](PARAMETERS.md). Include no machine paths or licensed inputs in a shared preset.
