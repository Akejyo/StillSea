# Windows x64 Core

v0.1.0 is a source-first release. No Core executable is offered in this release. Use [source setup](BUILD.md) and the [wizard](FIRST_RUN.md).

The Core design uses a bundled Python runtime, precompiled shaders and local, separately supplied FFmpeg and FFprobe. The external tools must match the exact pair required by the specific package. Do not copy a portable manifest into a source checkout. The portable layout identifier is independent of the application version. Review binary redistribution, third-party notices and clean-machine tests before any future Core distribution.
