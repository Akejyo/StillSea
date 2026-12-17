<details id="source"><summary>[[Source · local build|Source · 本地构建]]</summary>
<p>@entry</p>
<p>[[Use the source root in a fresh writable workspace. Install x64 CPython 3.12–3.14 with pip and venv, MSVC desktop C++, Windows SDK and compatible CMake 3.24 or later. Add the verified media bin to this terminal’s PATH. The sample generator replaces existing samples.|在全新可写工作区打开源码根。准备 x64 CPython 3.12–3.14、pip、venv、MSVC 桌面 C++、Windows SDK 和兼容的 CMake 3.24 以上版本。把核验过的媒体工具 bin 加到当前终端 PATH。生成示例会替换已有示例。]]</p>
<pre>.\scripts\setup.ps1
.\scripts\build.ps1
$py = '.\.venv\Scripts\python.exe'
&amp; $py -I -B -X utf8 -m stillsea doctor
&amp; $py examples\generate.py
$p = 'workspace\input\single-track\project.json'
&amp; $py -m stillsea preview --project $p --mode quick --output workspace\output\Quick.mp4 --new-output</pre>
<p>[[Open Start StillSea.cmd and choose B to import local music. Use P for a preview.|打开 Start StillSea.cmd，按 B 导入本地音乐，按 P 预览。]]</p></details>
<details id="tools"><summary>[[FFmpeg & FFprobe · verify Gyan 8.1|FFmpeg 与 FFprobe · 核验 Gyan 8.1]]</summary>
<p>[[Choose the Windows x64 static archive at the|前往]] <a href="@gyan">[[Gyan 8.1 release|Gyan 8.1 发布页]] ↗</a> · <a href="@winget">[[WinGet manifest|WinGet 清单]] ↗</a></p>
<p>[[Verify ffmpeg-8.1-full_build.zip before extracting it separately. Check both programs in ffmpeg-8.1-full_build/bin. Add this folder to PATH for Source. Compare each SHA-256 below.|选择 Windows x64 静态包 ffmpeg-8.1-full_build.zip。先核对 ZIP，再单独解压并核验 ffmpeg-8.1-full_build/bin 内的两个 EXE。将此目录加入 PATH。逐项比对以下 SHA-256。]]</p>
<pre>$zip = Read-Host 'ZIP'
Get-FileHash -LiteralPath $zip -Algorithm SHA256
$bin = Read-Host 'bin'
Get-FileHash -LiteralPath (Join-Path $bin 'ffmpeg.exe') -Algorithm SHA256
Get-FileHash -LiteralPath (Join-Path $bin 'ffprobe.exe') -Algorithm SHA256</pre>
<pre>ffmpeg-8.1-full_build.zip
587b1c37de29c5003d01cf65da10001bac43a58b88e61af0fc77c61daff04761

ffmpeg.exe
d1e2a156261ecc675081943197a85f08f2868784a0af499171ede89353edad31

ffprobe.exe
70872c3ffbc43d0b2c570f9837f54d6e9a832f4ca25463e9735b6a3ec0621478</pre>
<p>[[If any digest differs, stop and verify the exact archive and folder.|任一校验值不符时请停止，检查版本与目录。]]</p>
<pre>$env:Path = $bin + [IO.Path]::PathSeparator + $env:Path
ffmpeg -version
ffprobe -version</pre></details>
<details id="credits"><summary>[[Credits & third-party notices|作品署名与第三方声明]]</summary>
<p>Visuals by Akejyo　/　[[A Night at Sea · Glass Tide|海上的一夜 · 玻璃潮]]</p>
<p>[[StillSea rendered the moon and stars procedurally in Standard. The project composed and synthesized Glass Tide with Codex, without external recordings. The three-track study uses separate original music.|月面与星图来自 StillSea Standard 的程序化素材。项目借助 Codex 编写并合成《玻璃潮》，没有使用外部录音。三曲示例另用原创配乐。]]</p>
<p>EB Garamond · Copyright 2017 The EB Garamond Project Authors. <a href="assets/ebgaramond-OFL.txt">SIL Open Font License 1.1 ↗</a></p>
<p>[[FFmpeg and FFprobe are separate tools. They are not distributed here. See the publisher’s notices with each build.|FFmpeg 与 FFprobe 独立提供，本站未分发工具程序。使用前请阅读相应构建的发行声明。]]</p><p><a href="LICENSE.txt">MIT · [[Code|代码]]</a> · <a href="MEDIA_LICENSE.txt">[[Media terms|媒体条款]]</a></p></details>
