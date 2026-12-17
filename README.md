# StillSea

**Music becomes a place.**　[简体中文](README.zh-CN.md)

[![Emerald · Akejyo](site/images/emerald.jpg)](https://akejyo.github.io/StillSea/#film)

Turn your local playlist into a film. A giant moon holds still while the aurora follows the music and waves break its reflection. Direct a single shot or let a whole night unfold across tracks.

[Watch the film](https://akejyo.github.io/StillSea/#film) · [Explore the website](https://akejyo.github.io/StillSea/) · [Get started](#quick-start)

[Download v0.1.0](https://github.com/Akejyo/StillSea/releases/tag/v0.1.0) · Source release for Windows x64. Portable Core is planned separately.

## Quick Start

Extract the source to a short, writable path. Check the requirements below and [verify FFmpeg](docs/FFMPEG.md) first. Open PowerShell at the project root. The first check returns 2 before setup. Confirm the external tools are detected, then continue. After building, repeat the check for a zero exit code. Setup installs pinned dependencies via pip. The generator replaces sample files, so use a fresh folder.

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

Open workspace/output for the 4K still and short 1080p film with sound. If local script policy blocks setup, see [direct commands](docs/BUILD.md).

### Your music

Open **Start StillSea.cmd** and choose B. Drag in a local track, folder or project.json. Confirm the order, titles and covers. Use P to preview, S to save and R to render after reviewing the duration and destination. U resumes verified segments. Use music and artwork you have permission to use.

## Features

- Multi-timescale analysis looks ahead to musical changes. The procedural ocean and aurora respond at different speeds.
- Sequence tracks with interludes, continuous scene transitions and optional BBCA cinematic titles and album covers.
- Render on the GPU, check individual frames and resume long exports from verified segments.

## Direct with Codex

The wizard and CLI run independently. No Codex subscription or API key is required to render. Optionally open the source folder in Codex and use the [StillSea skill](.agents/skills/stillsea/SKILL.md).

> $stillsea Keep the moon still. Soften the aurora in the first verse, then let it widen before the chorus. Save a copy and show me a short comparison first.

Codex helps edit project settings and run local previews. Review the proposed changes and what you share with any external service.

## System Requirements

Windows x64, NVIDIA D3D11 GPU with H.264 and HEVC Main10 NVENC for preview and final export respectively, x64 CPython 3.12–3.14 with pip and venv, Visual Studio Desktop C++ with MSVC, Windows SDK and compatible CMake 3.24+, external FFmpeg and FFprobe on PATH. Tested locally on one Windows 11 PC with Python 3.14 and RTX 5060 Laptop. Standard uses generated maps. [Astronomical](docs/ASSETS.md) requires separate data.

## Documentation

[Build](docs/BUILD.md) · [First run](docs/FIRST_RUN.md) · [Playlist](docs/PLAYLIST.md) · [Direction](docs/ART_DIRECTION.md) · [Configuration](docs/CONFIGURATION.md) · [Export](docs/RENDERING.md) · [Studio](docs/STUDIO.md) · [Website](site/README.md) · [Changes](CHANGELOG.md)

## License & Credits

Visuals by Akejyo · Emerald · Glass Tide. Original program, shader, build and website code use [MIT](LICENSE). [Media terms](MEDIA_LICENSE.md) allow credited, noncommercial sharing of intact original showcase works with their source. Your own work stays yours. Fonts retain OFL 1.1. See [third-party notices](THIRD_PARTY_NOTICES.md).
