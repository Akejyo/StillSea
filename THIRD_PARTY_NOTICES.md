# Third-party notices

Akejyo licenses original code under [MIT](LICENSE). Third-party terms and [media rights](MEDIA_LICENSE.md) are separate.

## Distributed fonts

* [EB Garamond](https://github.com/google/fonts/tree/main/ofl/ebgaramond) Roman and Italic, for Latin type. Copyright 2017 The EB Garamond Project Authors. [Full SIL OFL 1.1 notice](assets/fonts/ebgaramond-OFL.txt).
* [Shippori Mincho](https://github.com/google/fonts/tree/main/ofl/shipporimincho) Regular, for Japanese type. Copyright 2021 The Shippori Mincho Project Authors. [Full SIL OFL 1.1 notice](assets/fonts/shipporimincho-OFL.txt).

Unmodified copies are included with their notices under the [SIL Open Font License 1.1](https://openfontlicense.org/open-font-license-official-text/). Keep both notices with the respective fonts. Do not sell the fonts alone or relicense them under a code license.

## External software and excluded inputs

Every entry below is excluded from the archive. External tools and dependencies are obtained by the operator. Check the exact package and bundled notices before any future binary distribution.

|Source|Use and license or status|Review needed|
|---|---|---|
|[Python](https://www.python.org/), [pip](https://pip.pypa.io/)|Interpreter and installer, PSF and MIT respectively|Standard local install|
|[NumPy](https://numpy.org/)|Audio and textures. Installed metadata lists BSD-3-Clause, 0BSD, MIT, Zlib and CC0-1.0. See wheel notices for bundled libraries.|Review if vendoring|
|[Pillow](https://python-pillow.org/), [fontTools](https://github.com/fonttools/fonttools), [psutil](https://github.com/giampaolo/psutil)|Rasterization MIT-CMU, font metadata MIT, telemetry BSD-3-Clause|Review if vendoring|
|[setuptools](https://pypi.org/project/setuptools/), [wheel](https://pypi.org/project/wheel/), [packaging](https://pypi.org/project/packaging/)|Build backend and helpers, MIT or BSD family and dual Apache/BSD packaging terms|Build only|
|[CMake](https://cmake.org/), [Microsoft VS and SDK](https://visualstudio.microsoft.com/)|Native build, BSD family and Microsoft terms respectively. D3D11 and D3DCompiler are system dependencies.|Review if redistributing runtimes|
|[NVIDIA](https://developer.nvidia.com/video-codec-sdk)|Driver, NVENC and optional nvidia-smi telemetry under vendor terms|Review driver and codec rights separately|
|[FFmpeg and FFprobe](https://ffmpeg.org/legal.html)|External decoding, analysis, muxing and verification. LGPL/GPL status depends on build options. No codecs copied.|Check specific build and local patent obligations for distribution|
|[Microsoft typography](https://learn.microsoft.com/en-us/typography/fonts/)|Gill Sans MT, Yu Gothic and Microsoft YaHei if installed. Proprietary local faces.|Do not redistribute without permission|

The native target uses the C++17 standard library and Windows SDK interfaces for DXGI, Direct3D 11 and D3DCompiler. No third-party C++ library is vendored. The Gyan 8.1 full static pair reports GPL version 3 or later. See [external setup](docs/FFMPEG.md). Source includes neither tool. Before shipping [Core](docs/PORTABLE.md), inventory actual runtimes, bundled libraries, license texts, redistribution conditions and source obligations separately.

## Examples and website

Example code synthesizes signals and draws geometric art locally. Standard generates the sky and moon. Site scripts and styles are original, using browser APIs. Pages carries the two EB Garamond faces and their OFL notice. The site stills and separately supplied films feature Akejyo's work, including Emerald and the original Glass Tide score composed and synthesized with Codex. See [asset checksums](site/assets.json). No user recordings, commercial covers, scientific maps or system font files are bundled.

## Optional astronomical source maps

No astronomical map is shipped. The optional downloader retrieves [CGI Moon Kit](https://science.nasa.gov/svs/cgi-moon-kit/) and [Deep Star Maps 2020](https://science.nasa.gov/svs/deep-star-maps-2020/) from NASA Goddard Space Flight Center Scientific Visualization Studio. Credit Ernie Wright, the LRO LROC and LOLA teams, Hipparcos-2, Tycho-2 and Gaia DR2 including ESA/Gaia/DPAC. See the complete [inventory](docs/ASTRONOMICAL_SOURCES.md), [rights review and credit guidance](docs/ASSET_LICENSE_AUDIT.md) and [NASA media guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/). These sources have their own terms. No sponsorship or endorsement is implied.
