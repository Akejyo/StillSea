# StillSea

**Music becomes a place.**　[English](README.md)

[![翠幕 · Akejyo](site/images/emerald.jpg)](https://akejyo.github.io/StillSea/zh.html#film)

把一张本地歌单，变成海上的一夜。巨月静悬，极光随乐声舒展，海浪打碎它的倒影。可以只拍一个镜头，也可以让整夜的天色随着曲目推移。

[观看短片](https://akejyo.github.io/StillSea/zh.html#film) · [探索官网](https://akejyo.github.io/StillSea/zh.html) · [快速开始](#快速开始)

[下载 v0.1.0](https://github.com/Akejyo/StillSea/releases/tag/v0.1.0) · Windows x64 源码版。便携版 Core 将另行准备。

## 快速开始

完整解压到较短的可写目录。先检查下方系统要求并[核验 FFmpeg](docs/FFMPEG.md)。在工程根目录打开 PowerShell。首次安装前检查返回 2，请先确认外部工具已识别，构建后重查应返回 0。安装脚本通过 pip 安装固定依赖。示例生成器会替换同名示例文件，请使用新目录。

~~~powershell
& '.\Start StillSea.cmd' --check --en
.\scripts\setup.ps1
.\scripts\build.ps1
$py = '.\.venv\Scripts\python.exe'
& $py -m stillsea --version
& $py -m stillsea doctor
& $py examples\generate.py
$p = 'workspace\input\single-track\project.json'
& $py -m stillsea frame --project $p --profile final --time 12 --output workspace\output\Still.png --new-output
& $py -m stillsea preview --project $p --mode quick --output workspace\output\Quick.mp4 --new-output
~~~

在 workspace/output 查看 4K 静帧和 1080p 有声短片。若执行策略限制脚本，可用[直接构建命令](docs/BUILD.md)。

### 使用自己的音乐

打开 **Start StillSea.cmd**，按 B，拖入本地音频、文件夹或 project.json。确认顺序、标题和封面。按 P 预览，S 保存，核对时长与路径后按 R 渲染。按 U 校验并接续已完成的分段。请使用有权使用的音画素材。

## 核心功能

- 多时间尺度分析提前感知音乐变化，程序化海洋和极光以各自的节奏响应。
- 歌单支持曲间留白、连续环境过渡和可选的 BBCA 电影标题与专辑封面排版。
- 使用 GPU 渲染，可检查单帧，也可以从校验通过的分段恢复长片导出。

## 用 Codex 指导演出

向导和命令行可独立运行。基础渲染无需订阅 Codex 或提供 API 密钥。也可在 Codex 打开源码目录，使用 [StillSea 技能](.agents/skills/stillsea/SKILL.md)。

> $stillsea 让月亮保持静止。第一段主歌的极光柔和一点，在进入副歌前逐渐舒展。另存副本，先给我看一小段前后对比。

Codex 可以协助调整项目配置并运行本地预览。请检查修改内容，留意向外部服务提供的信息。

## 系统要求

Windows x64，支持 D3D11 的 NVIDIA 显卡，预览和成片分别需要 H.264 和 HEVC Main10 NVENC。准备带 pip 和 venv 的 x64 CPython 3.12–3.14、Visual Studio C++ 桌面开发组件、MSVC、Windows SDK、兼容的 CMake 3.24+，并将外部 FFmpeg 和 FFprobe 加入 PATH。本机验证限一台 Windows 11、Python 3.14 和 RTX 5060 Laptop 电脑。Standard 使用程序生成的贴图，[Astronomical](docs/ASSETS.md) 需单独准备数据。

## 文档

[构建](docs/BUILD.md) · [首次使用](docs/FIRST_RUN.md) · [歌单](docs/PLAYLIST.md) · [艺术指导](docs/ART_DIRECTION.md) · [配置](docs/CONFIGURATION.md) · [导出](docs/RENDERING.md) · [Studio](docs/STUDIO.md) · [网站](site/README.md) · [更新记录](CHANGELOG.md)

## 许可与致谢

Visuals by Akejyo · 《翠幕》 · 《玻璃潮》。自有程序、着色器、构建脚本和网站源码采用 [MIT](LICENSE)。原创展示作品须保留署名和来源，可按[媒体条款](MEDIA_LICENSE.md)非商业分享完整原作。用户自有作品的权利归用户。字体沿用 OFL 1.1，见[第三方说明](THIRD_PARTY_NOTICES.md)。
