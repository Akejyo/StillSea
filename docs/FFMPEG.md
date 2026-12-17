# External FFmpeg and FFprobe

Source resolves ffmpeg and ffprobe on PATH. The known working Windows x64 pair comes from the static **ffmpeg-8.1-full_build.zip** under [Gyan 8.1](https://github.com/GyanD/codexffmpeg/releases/tag/8.1). Compare the archive with the [WinGet manifest](https://raw.githubusercontent.com/microsoft/winget-pkgs/master/manifests/g/Gyan/FFmpeg/8.1/Gyan.FFmpeg.installer.yaml), then extract to a separate location. Use ffmpeg-8.1-full_build/bin. A different distribution can have different features or licenses.

|File|SHA-256|
|---|---|
|ZIP|587b1c37de29c5003d01cf65da10001bac43a58b88e61af0fc77c61daff04761|
|ffmpeg.exe|d1e2a156261ecc675081943197a85f08f2868784a0af499171ede89353edad31|
|ffprobe.exe|70872c3ffbc43d0b2c570f9837f54d6e9a832f4ca25463e9735b6a3ec0621478|

~~~powershell
$zip = Read-Host 'Archive'
Get-FileHash -LiteralPath $zip -Algorithm SHA256
$bin = Read-Host 'Extracted bin folder'
Get-FileHash -LiteralPath (Join-Path $bin 'ffmpeg.exe') -Algorithm SHA256
Get-FileHash -LiteralPath (Join-Path $bin 'ffprobe.exe') -Algorithm SHA256
~~~

If a digest differs, stop and check the archive, version and directory. Do not substitute shared, essentials or latest for this verified pair. Once verified, use the same PowerShell session.

~~~powershell
$env:Path = $bin + [IO.Path]::PathSeparator + $env:Path
ffmpeg -version
ffprobe -version
~~~

Run doctor after setup. Preview needs h264_nvenc, final needs hevc_nvenc with Main10. Check AAC, MP4, ffmetadata, H.264/HEVC metadata filters, PCM and rawvideo pipes, audio decoding, resampling, scaling, image codecs, concatenation and stream probing. Optional maps require TIFF/EXR. Encoder names alone do not verify hardware support. Both executables are external. See [notices](../THIRD_PARTY_NOTICES.md).

中文版：从上方发行者链接获取静态 x64 压缩包，逐项核对三个 SHA-256，确认一致后在当前终端把 bin 加入 PATH。检查不符时请停止使用，重查版本和目录层级。源码使用 PATH 查找工具，未来 Core 的固定哈希检查是独立机制。
