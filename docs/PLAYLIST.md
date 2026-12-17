# Playlist v2

Set version to 2. Use either directory for a non-recursive natural sort of ordinary local files or tracks for exact ordering. Audio identity is a content hash. Each occurrence has its own optional unique string id, otherwise item-N with collision avoidance. Display ordinals start at 01. IDs never name files. Replace file with a WAV, MP3, M4A, FLAC or OGG path relative to the declaring JSON. Reuse it with different names, styles or gain. Styles include deep-night, emerald-aurora, dawn, daylight and twilight.

```json
{"version":2,"title":"Waves","artist":"My Studio","typography":true,
 "tracks":[{"file":"a.wav","style":"deep-night","gap":2},
 {"id":"return","file":"a.wav","title":"Reprise","style":"dawn","gain_db":-1.5}]}
```

Set gap (default 4 seconds), fade_in and fade_out (default 0) on the project or a track. Project trim_db defaults to -2.5. A track can add gain_db. Peaks outside PCM16 range stop the mix. Last gaps are ignored. Explicit fades must fit. Inherited fades shrink to fit the remaining samples. Gap positions round once at 48 kHz. Decoded PCM defines duration even if AAC container timestamps disagree. At least 1 ms is required and the complete stereo PCM16 film including titles must fit in RIFF (about 6 h 12 min). In practice use at least one video frame for each item to be visible.

Title, artist and album use overrides then local tags. Missing titles fall back to filenames. Artist and album can be empty. An explicit image, an attached picture, adjacent cover, front, folder or album image and an original placeholder are tried in order. Images are EXIF-oriented and centrally cropped. Optional typography defaults off. Enable it for BBCA, set the project artist to control the credit, add subtitle, ending and translation as desired. Set playlist_page false to omit pages. An opening lasts 19 seconds plus 21 per eight-track page. Closing lasts 30 seconds. The cover lead is capped at three seconds and the hold plus exit never exceeds the song. Long labels shrink and truncate with an ellipsis. Font coverage depends on the installed faces.

Style changes use gap centers. Window length in seconds is the lesser of transition (45 by default) and the gap plus 96% of the shorter adjacent track. No active transition overlaps another. No authored film keys are implicitly selected. Old projects without version retain v1 behavior.

Use one CLI writer per workspace. Locks are OS byte-range locks and release with the process. Zero-length lock markers may remain. PCM, NPZ and mix SHA sidecars are committed last. Layer packs are regenerated from the current inputs. Segment signatures include the evaluated index and pack. Re-run prepare to repair damaged audio caches. The playlist integration test is `python tests/integration/playlist.py` in the installed environment.

## v2 timing option

The default m4a_timing value decoded retains every decoded sample. Set it to packet on the project or playlist to request end trimming only for AAC-LC M4A with verified 1024-sample priming, consecutive packet timestamps, matching time base and a partial final packet ending at the declared sample count. Both PCM paths then limit native samples before resampling. Other layouts use decoded timing. Check the row's packet_end in cache/index.json. The 3-second fixture emitted 144893 sample frames by default and 144000 with packet timing. A playlist style is the automatic foundation. A project scene or direction can override its controls.

## Review clocks

Use [Quick, Track and Story](STUDIO.md) after decoding. IDs refer to occurrences, including repeated files. Quick preserves gaps. Track selects a single occurrence. Story cuts only its review copy.
