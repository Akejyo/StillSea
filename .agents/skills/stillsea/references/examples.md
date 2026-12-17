# Examples and checks

“$stillsea 用这个目录做一张深夜歌单，开头安静，中间出现翠绿极光，最后两首慢慢天亮，署名 Akejyo。先给故事板和 30 秒故事预览，不要出成片。”

Use analyze on the ordered input, then new. Adapt this small example to actual IDs, timing and evidence. Record assumptions and choices. Ask for a directory only if it is missing.

```json
{"operation":"new","request":"Quiet opening and emerald middle","config":{"version":2,"artist":"Akejyo","directory":"music","direction":{"keyframes":[{"at":{"progress":0},"values":{"aurora.intensity":0.4}},{"at":{"progress":0.5},"values":{"aurora.intensity":1.2}}]}}}
```

Then review with mode story and seconds 30. Verify intervals, sheet and audio. For “只把第三首的极光强度降低 20%” use changes {"attenuate":{"track":"item-3","aurora_factor":0.8,"edge_seconds":0.5}} if item-3 is really third. Lock ranges, compare and report. For longer dawn, use {"retime":{"channels":["atmosphere.dawn"],"from":{"track":"item-4","progress":0.65},"to":{"track":"item-4","progress":0}}} only if that exact cue exists. Undo and check the prior revision.

“$stillsea Show just the second occurrence. Turn typography off and keep every track and resource.” Branch using changes {"typography":false}, then review mode track with track "#02". Check order, assets, credit and new film offset. Do not export.

“我想用真实月球，但先别下载。” Use capabilities, explain missing files and wait. Check that no acquisition or substitute occurred.
