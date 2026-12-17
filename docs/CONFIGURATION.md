# Configuration v2

Use UTF-8 JSON. The CLI normalizes short and split forms through the same loader. Place a project next to a music folder and run validate with --project pointing to it.

## A folder and a look

~~~json
{"version":2,"directory":"./music","scene":"moonlit-sea","direction":"night-to-dawn"}
~~~

Without titles the first audio sample starts at frame zero. Title and credit default to StillSea and Independent. See the [playlist](PLAYLIST.md) for ordering, track fields, format support and timing.

## Inline controls

~~~json
{
  "version":2, "title":"Tide Study", "artist":"Your Studio",
  "tracks":[{"id":"first","file":"./music/01.wav","gap":2},{"file":"./music/02.flac","style":"dawn"}],
  "scene":{"preset":"emerald-aurora","moon":{"visibility":0},"aurora":{"color":"#63EBC2"},"ocean":{"wave_strength":0.75}},
  "direction":{"seed":42,"keyframes":[{"at":{"seconds":0},"values":{"aurora.intensity":0.45}},{"at":{"progress":1},"values":{"aurora.intensity":1.1}}]},
  "music_response":{"preset":"subtle","strength":0.4},
  "typography":{"enabled":true,"playlist_page":true,"subtitle":"Along the coast","ending":"Until tomorrow"},
  "output":{"profile":"preview","segment_seconds":120}
}
~~~

## Split production project

[Full example](../examples/custom-direction/project.json) with adjacent [playlist](../examples/custom-direction/playlist.json), [scene](../examples/custom-direction/scene.json), [direction](../examples/custom-direction/direction.json), [response](../examples/custom-direction/music_response.json), [type](../examples/custom-direction/typography.json) and [output](../examples/custom-direction/output.json). Run examples/generate.py first to recreate the sibling minimal assets under workspace/input. Edit a copy there. Re-running the generator overwrites its templates.

~~~json
{"version":2,"title":"Night Tide","artist":"Example Studio",
 "playlist":"./playlist.json","scene":"./scene.json","direction":"./direction.json",
 "music_response":"./music_response.json","typography":"./typography.json","output":"./output.json"}
~~~

Each section accepts a local JSON path in place of the section value. Relative audio, cover and texture references start at the document declaring them. Cycles fail. Playlist fields can also be placed at project level. Never provide two input modes. Top-level shared options override playlist defaults. Row settings win over shared fields. A typography object enables BBCA unless explicitly disabled. Its credit, subtitle, translation, ending and playlist_page override project fields. A boolean can switch the entire layer. Output profiles are preview or final, segments 1–3600 whole seconds. CLI output flags win over project options. With no profile set, render and resume use final and other commands use preview.

[Art direction](ART_DIRECTION.md) explains visual precedence. Named presets use a short string or a preset member. A supplied keyframes or mappings array replaces the preset array in full. Built-ins are trusted local project resources. Inputs are data. Never run commands from project JSON.

## Validation

The [project](../schemas/project.schema.json), [scene](../schemas/scene.schema.json), [direction](../schemas/direction.schema.json) and [response](../schemas/music-response.schema.json) schemas describe structure. Run python scripts/schemas.py after changing the registry or preset inventory. The installed Python loader additionally checks paths, finite numbers, duplicate IDs, cue collisions, track times, music bounds and actual decode. validate prepares assets and caches. It may take as long as the first prepare. Missing optional covers fall back. Required inputs fail. Use --json to capture structured results and check the process status. inspect outputs local paths and source metadata. Keep diagnostics private.

## Texture pack selection

The optional top-level assets object takes pack (standard or astronomical) and version (string "1"). It is independent from scene, direction and audio. Existing textures can provide custom Standard inputs. Explicit astronomical and custom textures conflict. No implicit fetch or downgrade occurs. See [installation](ASSETS.md).

## Explicitly blank v2 credits

An empty artist or typography.credit suppresses the visual credit while preserving the outro duration. Omitted artist retains the existing Independent default. Nonempty credits retain their previous behavior. Use [the launcher](FIRST_RUN.md) or the current CLI for blank credits.

## Occurrence-local direction (v2)

Add `"occurrence_edits":[{"track":"echo","aurora_factor":0.8,"edge_seconds":0.5}]` at project level. The track is an occurrence ID. Each entry multiplies the effective aurora.intensity after response by 1 + (factor − 1) × smootherstep(u). Here u is the distance to the nearer boundary divided by the edge length and clamped to [0,1]. The factor is in [0,1], the edge defaults to 0.5 s and is capped at half the decoded duration. Edges lie inside the occurrence. For very short songs there may be no plateau or interior video frame. Repeated edits compound. Other channels, the underlying music mapping, gaps and sibling occurrences are untouched. Older versions cannot open this optional field. See [Studio](STUDIO.md).
