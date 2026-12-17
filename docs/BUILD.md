# Building from a clean checkout

StillSea targets a writable Windows x64 checkout. Use x64 CPython from [Python](https://www.python.org/downloads/windows/), with venv and pip. Install [Visual Studio or Build Tools](https://visualstudio.microsoft.com/downloads/) with Desktop development with C++, the x64 compiler, Windows SDK and CMake tools. A separate [CMake](https://cmake.org/download/) on PATH must support your installed Visual Studio generator. Use a normal PowerShell session without a forced Ninja or Win32 generator. Install the [NVIDIA driver](https://www.nvidia.com/Download/index.aspx) and a [Windows FFmpeg build](https://ffmpeg.org/download.html) including ffprobe, h264_nvenc, hevc_nvenc, h264_metadata, hevc_metadata and native AAC. Add its bin directory to PATH and reopen PowerShell.

## Verified environment

|Layer|Local run|
|---|---|
|OS and GPU|Windows x64 10.0.26200, GeForce RTX 5060 Laptop GPU, driver 621.40|
|Python|CPython 3.14.3 AMD64, isolated venv, editable source install. Declared range 3.12 through 3.14. Other minors untested.|
|Runtime|NumPy 2.4.4, Pillow 12.2.0, fontTools 4.62.1, psutil 7.2.2|
|Build isolation|setuptools 81.0.0, wheel 0.46.3, packaging 26.0|
|Native|CMake 4.3.1-msvc1, VS 18, MSVC 19.51.36248, x64 C++17 Release, SDK 10.0.26100.0|
|Media|FFmpeg and FFprobe 8.1 full build. The integration test also encodes MP3 and Vorbis.|

Run the [quick start](../README.md). To choose the interpreter pass its full path using the setup script's -Python option. If script execution is restricted, run the equivalent commands directly without changing system policy.

```powershell
python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -e .
& $py -m pip check
& $py -m stillsea build
& $py -m stillsea doctor
& $py -m unittest discover -s tests\unit -v
& $py tests\integration\smoke.py
```

Python uses standard imports. The editable checkout provides the top-level assets, presets, scene, shaders and CMake project. A wheel-only installation is outside this release. The installer can use PIP_NO_INDEX and PIP_FIND_LINKS with your own compatible wheel cache. The source archive contains no wheel files. No package is needed from a global site-packages directory. Do not use Python optimization flags that disable assertions.

## Build lifecycle

The controller finds vswhere through the Windows installer location, finds CMake on PATH or via the selected VS installation and asks CMake for the x64 generator. CMake selects the compiler and SDK. HLSL uses D3DCompiler with the repository shader folder as the child's working directory. No FXC path is required. The executable checks NVIDIA adapter, feature level, FP16 sampling and targets, sRGB mip generation and typed UAV formats. Doctor also executes a one-frame encode for each profile.

Native sources, both CMake files and the shader tree participate in the cache namespace. A stamp verifies executable and VS/PS/CS hashes. Use build --force after changing the compiler or driver. Use a fresh workspace after moving the checkout because CMake records absolute paths. Keep jobs serial within each workspace. Check disk space before long jobs. Raw PCM and the two WAV masters alone can consume several GB per hour, in addition to segment and final MP4 files.

Troubleshooting starts with doctor. For compiler failures inspect CMake output or the D3D compiler diagnostic. For video failures inspect workspace/logs and run ffmpeg -encoders. A missing glyph needs a locally licensed font. A cue overlap requires shorter authored transitions or longer tracks. For v2, repeat prepare to repair a damaged audio cache. Use a fresh workspace for v1 recovery.

## Release checks

After setup and build, run the following in PowerShell at the source root. Use a disposable workspace. test.ps1 includes the v2 playlist suite. The parameter suite uses the generated minimal song and real GPU readback. The development schema generator uses the installed package.

~~~powershell
$py = ".\.venv\Scripts\python.exe"
& $py examples\generate.py
.\scripts\test.ps1
& $py tests\integration\parameters.py
~~~

For an offline install point PIP_FIND_LINKS to a compatible wheel directory including build requirements, and set PIP_NO_INDEX to 1 before setup. Wheels and installed software are external dependencies.

## Optional asset integration

See [pack commands](ASSETS.md). Local tests use a generated Standard pack. Independently provision the three verified source files before running python tests/integration/assets.py --from DIR. Only the separate --online test requires networking. Use a clean workspace to measure cold builds.

## Startup checks

The double-click launcher and scripts/setup.ps1 share host.py. The launcher can create a separate repair venv. The PowerShell wrapper explicitly targets .venv for the original scripted flow. scripts/build.ps1 and the wizard use the same CLI build. --check on the launcher never starts a native build. doctor retains its earlier auto-build behavior. See [first run](FIRST_RUN.md).
