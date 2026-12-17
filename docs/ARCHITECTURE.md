# Architecture

The source checkout owns a single authored scene. The CLI owns orchestration. Python prepares arrays, samples clocks and launches a short-lived native process for each range. C++ owns GPU state. Only the child renderer uses the shader folder as its working directory. There are no history-dependent imports, editor processes or background services.

## Audio and motion

1. Resolve each project-relative file. Decode stream zero twice with FFmpeg at 48 kHz stereo. Signed 16-bit WAV feeds analysis and interleaved float32 preserves headroom for mixing. Require matching sample counts. Index tracks and gaps by integer sample offset. No universal fade is added.
2. Resample the analysis WAV to signed 16-bit mono at 24 kHz. Sidereal's migrated analyzer uses 1024 samples every 240 samples. A temporal median over 21 windows and neighboring frequency power estimate harmonic content. Positive spectral changes drive low and high event selection with adaptive thresholds and refractory intervals. The low events merge nearby attacks and allow at most two active swells, spaced 2.8 seconds for a 5.4-second lifetime. Treble events remain available. The meteor vector stays zero in the film.
3. Centered repeated box filters smooth the harmonic bed, timbre, bass and long energy. Three 100 Hz curves drive the live frame. A separate pass measures RMS, bins 1–2, 3–10, 11–170 and 171–512, positive spectral flux and 25/1001-sample RMS means on the feature clock. Local flux peaks above the 95th percentile produce onset times.
4. The NPZ stores curves, event tuples, features, onset times and bounded future indices. EvaluateMusicState samples at 50, 250, 1000, 3000 and 10000 ms ahead using interpolation. This diagnostic API is distinct from the film shader inputs. The production packet uses the curves, event history and gain. It does not predict music with a trained model.
5. The mixer works in two-second blocks with optional sample-domain smooth fades, the original -2.5 dB trim, a peak check and rounding to stereo PCM16. One master adds only opening, closing and last-frame silence. The interlude has no audio bus. Visual response relaxes toward natural values before the next attack.

## Clocks and frame ABI

Film time is n/24. Subtract the intro to get continuous simulation time. Clamp it to playlist bounds for music and world evaluation. Typography evaluates film and track-local windows. A single track holds its selected environment instead of borrowing the full film's opening and closing keys. The multi-track world merges timed keys, gap-centered intervals and per-parameter curves. Linear RGB multipliers interpolate with a bounded luminance-preserving saturation correction for aurora color. Aurora speed is integrated analytically with a fixed seed. A seek reconstructs the same pose, event ages and exposure.

Each little-endian packet carries 24 float4 scene vectors followed by four float4 post vectors. The post block starts at byte 384 and holds EV, visibility, absolute frame number, plate ID and twelve opacities. Total size is 448 bytes. C++ supplies viewport, plate rectangle and output dimensions separately. Static assertions, the layout probe and a Python test check sizes and HLSL ordering.

## Rendering and type

Film.hlsl includes Night.hlsl, whose common, environment, aurora and ocean fragments retain original evaluation order. The ray, star map, lunar intersection, air attenuation, aurora volume, distance filtering and reflected sky remain in that path. The scene uses the existing exposure and filmic curve and stores the mapped result in RGBA16_FLOAT.

The BBCA preset keeps reference coordinates, tracking, weights, grouping, morning palette and exposure. Pillow rasterizes supersampled glyph masks. Cropped RGBA and byte group IDs are packed together with a rectangle. The GPU applies EV, the existing display transfer, opacity and foreground composition over the moving background. Finish.hlsl uses BT.709 luma weights, limited range, 2×2 chroma averaging and frame-addressed dither to write P010 or NV12. The display function remains sRGB-like and the video metadata signals BT.709 as in the reference. Typography and lunar source texels remain eight-bit.

Five staging surfaces feed a binary stdout pipe. FFmpeg encodes video-only parts. The muxer concatenates validated video and encodes a single selected PCM range to AAC. It writes chapters and, when necessary, repairs the first QuickTime chapter delay inside the temporary faststart MP4. See [rendering](RENDERING.md).

## Version 2 data flow

* project and configuration normalize directory discovery, ordered instances, metadata, presets and independent files into a checked specification. The audio playlist module constructs a sample-indexed timeline and content-addressed PCM, feature and mix caches.
* Automatic styles create a foundation. The parameters registry defines the public surface. Direction resolves film-independent tracks and phase integrals. Response prepares seekable envelopes. Director emits artist state and packs v2 optics into the same 448 bytes. Song.w selects version 2. Spare channels store scalar values, pairs of quantized controls or three 8-bit linear gains. The compatibility branch preserves the earlier math.
* Score computes film clocks, paged BBCA opacity, chapter positions and the single audio master. Cropped foregrounds are serialized incrementally. Native code indexes offsets and uploads the active plate. GPU texture residency for type stays bounded. Analysis and response memory still grow with duration.
* inspection provides data and proof sheets. export verifies committed parts before reuse. The optional STILLSEA_VERIFY_CONSTANTS=1 test copies native constant buffers back for comparison.

## Optional assets

The project loader validates pack selection. assets/cache.py resolves verified, versioned workspace data before scene evaluation. Only explicit asset subcommands acquire data. The selected folder supplies the unchanged native two-texture interface. Absolute-time evaluation and the 448-byte packet remain independent from acquisition. Native shader selection is per invocation.
