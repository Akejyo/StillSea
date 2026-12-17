# Direction tracks

~~~json
{"seed":42,"keyframes":[
 {"at":{"progress":0},"curve":"smootherstep","values":{"aurora.intensity":0.45,"ocean.wave_speed":0.7}},
 {"at":{"track":"first","progress":0.5},"curve":"ease-out","values":{"aurora.intensity":0.9}},
 {"at":{"from_end":2},"values":{"ocean.wave_speed":1.12}}
]}
~~~

Use as direction in a project with an instance named first and enough duration. Each at requires one of seconds from the beginning, progress between 0 and 1 inclusive, or nonnegative seconds from_end. A track ID selects the decoded song without its following gap. Otherwise use the playlist including interludes and excluding titles. Replace first with an explicit stable ID before reordering. During prepare, positions resolve to seconds rounded to nine decimal places. A duplicate time for one parameter fails. Different parameters can share a time. A cue at progress 1 can fall just after the last sampled frame.

Each parameter sorts independently. A missing time-zero knot inherits the initial foundation with smootherstep interpolation. The last value persists. The left key sets the outgoing curve, default smootherstep. Options are hold, linear, smoothstep, smootherstep, ease-in, ease-out and ease-in-out. Use smootherstep for joins with zero endpoint slopes. Hold is an intentional step. Linear and one-sided easing can introduce slope changes.

Colors blend in linear light with bounded saturation recovery for the aurora. Orientation takes the shortest arc. Speed tracks use the analytical integral of each polynomial interval and constant-rate endpoint extensions. Seeking never restarts phase. The continuous simulation clock is film seconds minus title duration. The environment holds the endpoint outside the music. The same normalized direction stretches to the playlist length while the local simulation keeps time in seconds. See [night-to-dawn](../presets/directions/night-to-dawn.json).
