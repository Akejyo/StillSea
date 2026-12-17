# First run · 第一次创作

## 中文

使用可写本地路径，完整解压。系统工具由用户安装。先看 [构建要求与官方链接](BUILD.md)。需要 Windows x64、64 位 CPython 3.12–3.14（含 pip 和 venv）、VS C++ 桌面开发、MSVC x64、Windows SDK、与 VS 版本匹配的 CMake 3.24+，以及 PATH 中的 FFmpeg 和 FFprobe。静帧需要 D3D11，预览和成片分别需要 H.264 与 HEVC Main10 NVENC，视频还需要 AAC。驱动或编码器缺失时可先尝试其他可用操作。

- **检查**　在工程根目录运行下方第一条命令。不会安装、编译或下载。缺少渲染器时 D3D11 待检测。编码器是独立小样试跑。每次检查生成本地日志和能力摘要。系统工具装好后重开窗口再试。双击入口使用同一 Python 安装逻辑及 CLI 构建命令，无需更改执行策略。
- **准备**　Y 安装固定依赖并编译。W 选择与当前解释器匹配的离线目录，含 pyproject.toml 中的运行与构建依赖及其依赖。也可设置 STILLSEA_WHEELS。已就绪的环境不重复安装或编译。原环境损坏或指向其他工程时，向导会建议新建 .venv-repair-N 并保留原件。此时复制向导输出中的解释器路径运行 CLI。
- **首次体验**　A 使用独立的 input/First Light，不会调用生成全部示例的脚本。示例总长 30 秒，静帧取第 12 秒，有声预览取 3–18 秒。编辑过的版本会被保留。输出默认在 workspace/output，重名自动编号。命令行直接指定旧输出路径仍沿用覆盖行为，添加 --new-output 可拒绝覆盖。
- **创作**　B 接受 WAV、FLAC、MP3、M4A、OGG、非递归目录和现有项目。路径在输入提示处拖入。先显示容器时长，再按实际解码采样计算时间轴。输入完整编号序列重排，回车确认。无封面会查找内嵌和相邻图片，最后使用生成图。标题、署名按文本处理。v2 输入空署名或用 - 清除时不生成署名层。未设置 artist 的旧项目保留默认值。启用 BBCA 时预览跳过长片头，默认 Quick 连播最多 15 秒，首曲过短时保留间隔并进入后续曲目。P 输入 T 02 或 T id:echo 只看指定曲目，自选秒数按全片 24 fps 对齐。验证过程会进行首次素材准备，后续调用复用缓存。
- **已有配置**　打开时直接验证，E 另存。v2 保留未编辑分文件引用，修改的分节可内联，媒体路径转绝对路径。高级显式参数仍优先。旧版可另存副本并继续通过文本编辑器编辑。移动项目或分享前检查这些路径。S 返回后可用 B 重新打开。项目文件和错误日志仅供本机使用。
- **恢复**　R 输出整片，T 仅保存第一段，U 校验后恢复。默认 180 秒一段，可在项目 output.segment_seconds 调整。先核对项目、片长、档位和文件名，再输入 RENDER。Ctrl+C 后等进程停止，重新打开同一项目并选 U。已提交且签名吻合的分段可复用，未完成段会重做。项目、输入或代码变化可能需要重新渲染。移动过的构建目录若 CMake 报路径冲突，请指定新的 STILLSEA_WORKSPACE。并行使用不同工作区。
- **天文图**　C 显示剩余下载量与缓存目录。D 安装或修复，I 导入，V 校验。按 B 返回。仅显式确认才取缺失的官方原图。约 136 MB 下载和 96 MiB 派生数据。参考 [来源](ASTRONOMICAL_SOURCES.md) 与 [使用边界](ASSET_LICENSE_AUDIT.md)。显式选择的天文项目不会回退。
- **排错**　D 显示能力，R 重查，L 打开本机日志目录。写入受限时优先换到可写目录。预检只覆盖必要初始空间，长片另需音频缓存、分段与最终文件空间。日志可能含媒体信息，默认不上传。若无 Python，按窗口中的官方下载链接安装后重开。首跑确认前可按 N 离开。

## English

The [homepage](../README.md) covers A through D. Install the [system prerequisites](BUILD.md) yourself. Use one trusted writable checkout and workspace. On a fresh machine the pinned build and runtime wheels must be available online or locally. W selects a local wheelhouse. STILLSEA_WHEELS accepts its absolute path. Setup preserves a broken or unrelated venv and may use .venv-repair-N. Use the interpreter printed in the generated command.

~~~powershell
& ".\Start StillSea.cmd" --check --en
& ".\Start StillSea.cmd" --batch --yes --prepare-only --en
~~~

The second command explicitly authorizes local setup, including pip downloads unless offline wheels were selected. The first checks the local installation, device and sample encoders without compiling, installing or fetching. Logs stay in the workspace or fall back to the temporary directory. Share only .share.json. Exit codes are 0 success, 1 setup declined, 2 incomplete or failed, and 130 interrupted input. Use --batch with redirected input for automated menu runs. The cmd shim receives launcher switches only. Pass media at the prompt.

First Light uses seconds 3–18 and a still at 12 s. Projects use actual decoded timing after validation. F and P accept optional absolute seconds. P defaults to Quick, up to 15 seconds including real gaps and subsequent songs. Type T 02 or T id:echo at P for one occurrence. See [Studio](STUDIO.md) for Story. Explicit empty v2 artist omits the credit. E saves copies and preserves advanced overrides. Edited sections may be inlined. References can contain absolute paths. Edit legacy copies externally. The wizard numbers colliding outputs. For CLI reproduction use --new-output with an unused target.

Use the same project and settings to resume with U after interruption. A committed segment must pass signature and video validation. Changes may require new renders. Keep enough storage for audio, parts and the final movie. Choose a new STILLSEA_WORKSPACE on moved CMake builds. Reopen after installing missing tools, then use D to retry. See [maps and offline repair](ASSETS.md). Explicit astronomical projects wait for a verified pack.
