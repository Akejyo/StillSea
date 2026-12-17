# StillSea Studio · 创作与审片

## 项目级使用 / Repository scope

解压时保留隐藏目录。用 Codex 打开包含 Start StillSea.cmd 的源码根目录，在新对话输入 `$stillsea`。如果从兄弟目录、旧工程或另一个工作区启动，改为打开此根目录，或明确要求读取[本项目的入口](../.agents/skills/stillsea/SKILL.md)。如果复制源码时遗漏隐藏文件，只从同版本候选包恢复整个 .agents/skills/stillsea 文件夹。已有同名文件先核对，避免覆盖。移除时将该文件夹移出发现路径，重开会话。无需改全局配置或自动信任。首次使用按[初始化文档](FIRST_RUN.md)准备本地环境。

Open the extracted source root in Codex. Keep the hidden .agents directory. Invoke `$stillsea` in a fresh chat. To restore it, copy the matching archive's complete skill folder to the same relative location only when absent. Move that folder outside the discovery path to disable it and restart the session. See [official discovery rules](https://developers.openai.com/codex/skills/). The skill interprets language in Codex. All Studio processing runs locally without an inference API. Use trusted local audio and an isolated writable workspace. Never publish local records or logs.

> $stillsea 用我指定的音乐目录做一张深夜歌单。开头安静，中间出现翠绿极光，最后两首慢慢天亮，署名 Akejyo。先给故事板和 30 秒故事预览，不要出成片。

> $stillsea Show just the second song with typography disabled. Keep the playlist and resources. Stop at the preview.

> $stillsea 只把第三首的极光减弱 20%，其他地方不动。用相同区间对照，告诉我第 18 秒对应原片哪里。

## Portable Core · 免编译

存在 portable.json 时，使用本目录 runtime/python.exe，所有模块参数以 -I -B -X utf8 -m 开头。先按[便携说明](PORTABLE.md)指定匹配的媒体工具目录，Studio 和向导使用同一工作区。下面的源版示例在便携版中将 .venv/Scripts/python.exe 换成 runtime/python.exe 并加 -B 即可。不要使用其他工程的 Python。

With portable.json select runtime/python.exe, use -I -B -X utf8, and point at the workspace containing the validated media reference. See [Core](PORTABLE.md). Skip source setup.

## Deterministic steps / 可中断流程

Run from the source root in PowerShell or use the absolute venv executable elsewhere. A creator can simply ask Codex. For automation use the following local contract. The example assumes an authorized folder called music containing only local inputs and a new job directory. Set one absolute workspace for the entire session.

```powershell
$py = (Resolve-Path .venv/Scripts/python.exe).Path
$ws = (New-Item -ItemType Directory -Force workspace/StudioDemo).FullName
$media = (Resolve-Path music).Path
function Invoke-StillSeaStep($job) {
  $request = Join-Path $ws ((New-Guid).Guid + '.json')
  $job | ConvertTo-Json -Depth 32 | Set-Content -LiteralPath $request -Encoding utf8
  $reply = & $py -I -X utf8 -m stillsea.studio --workspace $ws --allow-root $media --request $request
  if ($LASTEXITCODE) { throw $reply }
  ($reply | ConvertFrom-Json).result
}
Invoke-StillSeaStep @{operation='capabilities'}
$job = @{operation='analyze';request='Quiet night';config=@{directory=$media;artist='Akejyo'}}
$study = Invoke-StillSeaStep $job
$study.music.rows
$job.operation = 'new'
$job.choices = @('Keep Subtle throughout the playlist for restrained movement.')
$work = Invoke-StillSeaStep $job
$job = @{operation='plan';id=$work.id;revision=$work.revision;mode='story';seconds=30}
Invoke-StillSeaStep $job
$job.operation = 'review'
$reel = Invoke-StillSeaStep $job
$reel.directory
```

Check help with `-m stillsea.studio --help`. Successful operations print one UTF-8 JSON object with ok and result. Failed requests print ok=false, kind and error, exiting 2. Logs go to stderr. Input references resolve from the request or their section file. Repeat --allow-root for explicitly granted local directories. The launcher and legacy CLI accept general paths. Validate user-provided projects through Studio before calling those tools. The directory grant includes recognized adjacent covers. Keep the checkout, workspace and executable search path trusted. This is a reference check, not OS isolation for hostile decoders or concurrently swapped files.

Read the [operation reference](../.agents/skills/stillsea/references/commands.md), [examples](../.agents/skills/stillsea/references/examples.md) and [art guide](../.agents/skills/stillsea/references/art.md). Analyze prepares the actual mix, local textures and typography without starting the native renderer. Only import uses an existing project directly as a source. New and analyze with config default to v2, Emerald Aurora, Subtle, Standard and empty credit. Set typography true for BBCA. Import preserves the existing defaults. The offline schema checker implements the subset produced by scripts/schemas.py. It checks linked sections too. The v2 loader and timeline resolve IDs, fades, styles and conflicting times.

Each saved work uses creations/ID/REVISION inside the ignored workspace. Review receipts live under reviews/REVIEW_ID. Use list, status and history to reopen. The project remains executable with the ordinary CLI. Records contain the request, choices, assumptions, parent, changes, validation and input hashes. Directory order is frozen into explicit rows. Linked sections are saved alongside the project, with canonical names. Paths are relative where possible and absolute across drives. To relocate, move the entire tree together or use changes.relink with keys audio1, cover1, moon or stars and new absolute paths to identical content. Import changed media separately. An existing version is immutable. Use expected=current head for edits and undo. To branch use the chosen revision with the actual current head. Undo follows the selected parent. A failed step may leave diagnostic files but never selects an incomplete version. Do not manually mutate managed copies. Keep original media and pinned packs available.

## 三种预览 / Preview clocks

- P 默认 Quick。首曲较长时最多向后偏移 3 秒。首曲不足 15 秒时从音乐起点连播，保留间隔和后续歌曲。在第 360 帧或最后一个音乐采样所在帧结束。long_gap 表示间隔占比超过一半。可改用 Track 或 Story。
- P 输入 T 02 或 T id:echo。Track 取该次出现开头最多 15 秒，向内取完整帧。没有完整帧时只保留一个相交画面并隔离本曲音频，其余采样静音。极短跨帧输入只展示所选画面覆盖的部分。数字输入仍为成片绝对秒。无模式的旧 preview 默认仍从成片零秒开始，显式 --start 或 --duration 与新模式互斥。
- Story 以原片顺序选最多五段，默认约 30 秒，跳过完全落在长间隔中的中间分区。短歌单按真实长度连续播放。可以直接给绝对帧区间，重叠或相接区间合并。审片总长上限 60 秒。points 增加故事板取样，不会改变视频。使用 locate 将预览秒数向下取帧映射到原片。只在真实间隔中返回空曲目，也可手动选择片头和片尾。

All ranges are half-open at 24 fps, 2,000 stereo sample frames per video frame. The absolute film clock includes typography, the playlist clock subtracts music_start and the occurrence clock further subtracts the decoded row start. Story splices only selected absolute packets, cuts corresponding master PCM, then encodes AAC once. The map is local to a review. Compare with matching ranges and encoding. Changes to intro length require remapping by occurrence. Reuse verifies packet bytes, active typography layers, textures, shaders, renderer, encoding inputs and prior clip integrity. Studio has no final export operation. See [rendering](RENDERING.md) for separately authorized output.

## Music evidence / 音乐证据

按实际 48 kHz 立体声母轨，以半秒为块读取。整曲 RMS 和峰值使用 dBFS，含 trim、增益、淡入淡出及实际混音处理，静音记为 null。分段为至多三组等数量的半秒块，最后一块可能较短。时长不足两秒不推断段落。min/max 功率比低于 0.4 时给出曲内相对安静和增强窗口。曲间空白独立列出。

The existing feature cache uses 24 kHz mono with 240-sample hops. Columns are RMS, sub, bass, mid, high, positive spectral flux and short/long smoothed RMS. Spectral shares use squared Hann FFT magnitudes in bins 1–2, 3–10, 11–170, 171–512 at 23.4375 Hz per bin with the occurrence fade envelope. These are relative source features, independent of uniform gain and not estimates of the stereo master spectrum after limiting. Onsets are within-song flux maxima above the 95th percentile, further screened at 0.001 after fading. Render response curves remain unchanged. No BPM, source separation or subjective audition is inferred.
