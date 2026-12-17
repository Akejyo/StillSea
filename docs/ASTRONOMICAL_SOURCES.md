# Astronomical sources · pack version 1

Checked 2026-12-16. [Pinned manifest](../assets/manifests/astronomical-v1.json). File sizes are bytes. SHA-256 values below were measured by StillSea after official HTTPS acquisition. They are local integrity pins. No upstream checksum was found on the product listings. See [rights and credits](ASSET_LICENSE_AUDIT.md).

## Official input inventory

NASA Goddard Space Flight Center Scientific Visualization Studio (SVS), visualization by Ernie Wright. The [CGI Moon Kit](https://science.nasa.gov/svs/cgi-moon-kit/) is SVS 4720. Its color product combines the LRO Camera team’s Hapke-normalized Wide Angle Camera mosaic and LRO laser altimeter coverage near the poles. The selected 2025 sRGB edition preserves the high-byte values used by the historical scene. The terrain uses gridded LRO Lunar Orbiter Laser Altimeter (LOLA) data, spring 2019 subset. Both use longitude-latitude cylindrical mapping, 0° at center, north at top, east to the right.

|Input and HTTPS download|Encoding and units|Bytes|SHA-256|
|---|---|---:|---|
|[lroc_color_16bit_srgb_4k.tif](https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a004700/a004720/lroc_color_16bit_srgb_4k.tif)|4096 × 2048 TIFF, RGB unsigned 16 bits per channel, sRGB display base color, unitless|61891324|9731fa8af425b6c2f88f277ecca82bf8c603f3743894f64ed7b25c5bfefa22ff|
|[ldem_16_uint.tif](https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a004700/a004720/ldem_16_uint.tif)|5760 × 2880 TIFF, one unsigned 16-bit channel, 16 samples per degree, half-metres with offset, no color transform|33201026|45a2b32d56e81ed30db07fead8abc842b249b6511219d9ca2c53f81bc2dc5d62|
|[starmap_2020_4k_gal.exr](https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a004800/a004851/starmap_2020_4k_gal.exr)|4096 × 2048 OpenEXR, three HALF channels B/G/R, relative linear light, no asserted absolute photometry or ICC primaries|40550793|bce1d2c364720fd13ebbfaf1d444404a96b7cb4d7d8ddc88d44447358552361a|

[Deep Star Maps 2020](https://science.nasa.gov/svs/deep-star-maps-2020/) is SVS 4851. The galactic edition was corrected on 2021-01-04. It uses plate carrée, galactic longitude increasing left from the midpoint and north up. It includes the stellar population forming the Milky Way. Hipparcos-2, Tycho-2 and Gaia DR2 are primary sources. The studio also describes Yale Bright Star, UCAC3, XHIP and cross-checks. No extra bright-star or diffuse layer is added. Colors are visual estimates. Output HDR values sampled across all channels span 0 to 6.44921875.

## Alternatives examined

The same Moon Kit also lists original 2019 RGB8 maps. Both were downloaded and measured. These are visually adjusted gamma-encoded base colors with the same orientation and unitless channels. The 4K file does not reproduce the later albedo, even though its name and resolution look appropriate. The 8K edition has no native resolution advantage on this fixed 4096 × 2048 sampler. Both are excluded. The credits and use review for the kit also apply to them.

|2019 RGB8 TIFF|Bytes|Local SHA-256|
|---|---:|---|
|[lroc_color_poles_4k.tif](https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a004700/a004720/lroc_color_poles_4k.tif) · 4096 × 2048|13095388|918649a7f8ed2f1329b2cd95bb0d25483befdcb60ae1a66db681a637cc21344f|
|[lroc_color_poles_8k.tif](https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a004700/a004720/lroc_color_poles_8k.tif) · 8192 × 4096|50641970|4af8b0cd4d50c30851359d98e7e72040240dd8d03256b58b345b5b76e9edb4ef|

The Moon Kit full-resolution float EXR and higher-density DEMs would require a distinct resampling reference. [ESA Gaia EDR3](https://www.esa.int/media/the-colour-of-the-sky-from-gaia-s-early-data-release-3) presents a newer all-sky visualization with different processing. These alternatives were reviewed at page level only. No files, hashes or reproduction claims for those alternatives. Galactic EXR from SVS matches the intended color processing and orientation. Old SVS file links can redirect to a preview. Use the pinned assets host.

## Numerical recipe

1. Pillow reads RGB16 TIFF as RGB8 using high bytes. This matched every channel of the historical color intermediate. Rounding by division by 257 changed 5,737,417 channel values. Compute encoded luma with binary64 operations in order, truncating 0.2126 R + 0.7152 G + 0.0722 B toward zero. Do not convert to linear RGB before this archival operation.
2. Convert each DEM code to metres with (code − 20000) × 0.5 about the 1,737,400 m reference sphere. Equivalently add 0.5 × code to radius 1,727,400 m. Observed heights range from −8981.5 to +10685.5 m. Select the native pixel containing each destination pixel center. Take centered differences on the native grid before downsampling slopes. Wrap longitude and clamp latitude. The north difference uses decreasing row indices.
3. The pitch is 2π × 1737400 / 5760 metres. Divide the east difference by twice the pitch and by max(0.03, cos latitude) at the source row center. Divide north by twice the pitch. The polar floor is a numerical and artistic constraint. Encode each slope s as round(255 × clamp(1.055 × max(0,0.5+s)^(1/2.4) − 0.055, 0, 1)). The historical toe extends the power formula all the way down. A standard piecewise transfer changed 153 east and 59 north samples. Alpha is 255.
4. The GPU samples RGBA8 sRGB with mipmaps and reconstructs east and north tangent perturbations. Existing ray-sphere intersections, exposure, directional shading and low-elevation extinction remain unchanged. This is local bump lighting on a sphere of artistic scale. The silhouette is smooth and terrain casts no geometric shadows.
5. FFmpeg decodes the EXR into planar gbrpf16le. Interleave R, G, B and a unit alpha in little-endian half floats. Preserve HDR. Shader rotation, mip selection and bounded star/dust response apply at draw time. The existing reflection path uses reduced sky detail and omits individual stars. Moon and aurora remain reflected.

The [pack guide](ASSETS.md) covers verification. PNG container metadata and original compression are outside the binary texture contract.
