# Rendering and verification

Use the commands in the [README](../README.md). For every CLI invocation the working root is chosen by --workspace, then STILLSEA_WORKSPACE, then the checkout's workspace. Use an absolute project path when starting elsewhere. Keep the same workspace for resume. Set --output explicitly to preserve multiple cuts from the same start. Output is replaced only at the chosen path. Do not target your inputs.

## Version 2 inputs

Use [configuration](CONFIGURATION.md) and [playlist](PLAYLIST.md). validate and inspect run preparation. storyboard and compare render with the same native pipeline as frame. CLI times are film seconds including any opening. A render range rounds to frames. Chapters intersect that range. The intro has 19 seconds plus 21 per page when typography is active. Use separate workspaces and distinct output paths for concurrent jobs. A command locks its workspace and explicit output. Cached v2 PCM and analysis are checked by SHA. The segment signature covers the pack, audio, configuration dependencies, analysis, index, source, shaders, compiled renderer and FFmpeg version. Changed inputs start a separate segment set. Damaged parts are re-rendered on resume.

## Version 1 project inputs

The example JSON is a template. Its generator copies it into workspace/input/minimal next to its audio and cover. Project strings are UTF-8. A track has a unique two-digit id 01 through 08, title and file. The ID selects an authored style. BBCA needs a work title, subtitle, ending, project artist, track artist and square cover. Supply album and translation if appropriate. A work's artist is the configurable visual credit. Use single-line strings. The engine validates the reference boxes and reports overlap or missing glyphs instead of changing the composition. Latin and Japanese fallbacks are bundled. Additional Chinese characters may require a locally installed CJK font. System fonts can alter metrics.

The optional trim_db defaults to -2.5. Per-track fade_in and fade_out are seconds, defaulting to zero. The existing track gaps, transition lengths and overrides live in scenes/moonlit-sea/transitions.json. The gap defaults for the eight sequential slots are 4, 3, 5, 6, 8, 12 and 15 seconds. The corresponding interpolation windows are 45, 30, 60, 90, 120, 180 and 60 seconds. Preserve enough material on either side. The system rejects overlapping or negative windows. Single-track direct mode starts at music time zero. Typography adds a 40-second lead and 30-second tail. Album entrances use 3/2/1-second leads capped by the actual gap, then exit at +10 to +15 seconds.

## Profiles

|--profile|Frame|NVENC|Preset / CQ / lookahead|Output|
|---|---|---|---|---|
|preview|1920×1080 at 24|h264_nvenc High|p5 / 15 / 12|NV12 to avc1|
|final|3840×2160 at 24|hevc_nvenc Main10|p6 / 16 / 16|P010 to hvc1|

Both use HQ, VBR with target 0, three B frames, GOP 48, 24000 track timescale, limited BT.709 with centered 4:2:0 chroma and a single 48 kHz AAC stereo stream targeting 320 kb/s. Plate PNGs store isolated foreground only. Frame output expands the same YUV path to a 16-bit RGB PNG for inspection. Its precision is bounded by the chosen profile.

## Recovery

Ranges quantize to 24 fps and stop at the last frame. Use integer segment lengths. Segments contain video only. The run signature covers project, normalized index, mix, features, plates, source, configs, renderer, textures, shader bytecode, profile and FFmpeg version. Each part has a start, count, packet digest and media digest. Resume checks the signature, range, file hash and video probe. An interrupted partial file has no valid commit marker. Restart using resume with the original profile, range and segment length. A resume may reassemble an already complete output. Audio is cut from the master once, 2000 samples per video frame. Chapters are clipped to tracks intersecting the range. A range inside an interlude can have no chapter.

## Tests and limitations

scripts/test.ps1 runs doctor, the layout/analyzer unit suite, five decode cases, BBCA, an interlude and a stopped four-part export. Its controlled stop occurs after the first committed segment. It checks reuse by modification time and digest and compares concatenated packets to direct absolute evaluation. The short-clip verifier decodes video timestamps, checks contiguous audio packets, faststart and PCM cross-correlation in active half-second windows once per second. Use it on short clips because it loads audio into memory. The chapter correction is specific to the tested FFmpeg MOV layout and fails on unknown structures.

To compare local fixtures, run `python tests/regression/compare.py old.p010 new.p010 frames.json comparison` in the installed environment. The JSON is a list of absolute frame numbers. Both streams must be complete, tightly packed 3840×2160 P010 in that order. Metrics use the full Y, U and V sample population at ten bits. SSIM uses FFmpeg on planar ten-bit data. Heat intensity is the maximum absolute code error at each pixel and its chroma pair times 32, progressing from black through red to yellow and white. RGB PNGs and contact sheets are for inspection only.

## Review reels

See [Studio](STUDIO.md) for modes, absolute ranges and the review map. Story uses an explicit duration per video clip from cumulative 24 fps frame counts. The final renderer still uses its original full-film segmentation and chapter clock.
