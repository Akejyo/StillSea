# Music response

Use off, subtle, balanced or expressive, or supply a response object.

~~~json
{"enabled":true,"strength":0.6,"mappings":[
 {"source":"bass","target":"ocean.reflection_strength","amount":0.12,"lookahead":0.15,"attack":0.2,"release":2.5},
 {"source":"long_energy","target":"aurora.intensity","mode":"multiply","amount":0.18,"lookahead":4,"attack":3,"release":8}
]}
~~~

## Signal path

The existing analyzer runs at a 100 Hz feature cadence. rms, sub, bass, mid, high, flux, short_energy and long_energy are measured features. Each divides by the maximum of 0.001, its 97th percentile and 20% of its peak, then clamps to [0,1]. onsets makes a pulse train. melody, timbre and galaxy use the three existing smoothed curves, with a +0.45 offset on galaxy. Harmonic and percussive separation contributes internally to curves and events. Independent stems are unavailable. Legacy future-index diagnostics do not set film lookahead. Only active mappings use their own future offsets.

The engine applies track gain and fades, clamps, samples ahead within the current track, holds the last local value at its boundary, removes the threshold and rescales the remainder. A 100 Hz exponential follower uses separate rise and fall times. It stores the result for deterministic seeks. It decays through each gap. The next song starts from the residual level. No later song supplies an early transient. A short ocean attack and a slow aurora release reduce synchronous flashing.

Global strength ranges from 0 to 2. Each mapping supports enabled, amount from -4 to 4, threshold 0 to 1, lookahead and attack 0 to 60 seconds, release 0 to 120 seconds. Negative amount reverses the effect. In list order, delta equals strength × amount × filtered level. Add mode adds delta. Multiply mode multiplies by 1 + delta. Each step clamps to min and max, defaulting to the registry limits. Only [marked scalar targets](PARAMETERS.md) are legal. Threshold 1 suppresses the signal.

The master also scales built-in musical motion and the existing low-frequency swells. Set strength to zero or use off to bypass frame-time music evaluation and all mappings. Empty mappings alone retain the built-in response. Preparation still analyzes audio for reuse and inspection. Natural motion continues. CSV from inspect --curves samples raw features, resulting controls and mapped levels at 10 Hz. The off setting does not mute the soundtrack.
