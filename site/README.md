# StillSea on GitHub Pages

Python 3.12+ standard library. The site is served under /StillSea/. Build locally from the checkout root. The production option changes only the links and metadata. It never publishes.

The seven stills are in site/images. Original films are separate copyrighted media, excluded from Git. Use assets/motion.mp4 and assets/night-web.mp4 from an authorized, checksum-verified StillSea v0.1.0 Pages archive. Check [Releases](https://github.com/Akejyo/StillSea/releases) for the matching Pages attachment and SHA256SUMS.txt. Compare Get-FileHash -Algorithm SHA256 to the reviewed digest before extraction. Point --media at the extracted assets folder. Each input digest is also pinned in [assets.json](assets.json). A missing file or changed byte stops the build.

~~~powershell
$media = Read-Host 'Path to extracted assets'
python -B site/build.py --assets . --media $media --out workspace/web
python -B site/preview.py workspace/web/dist --port 49381
~~~

Open http://127.0.0.1:49381/StillSea/ in your browser. Stop with Ctrl+C. For the deployment build add --public and use a separate empty output directory. Verify files.json and SHA256SUMS.txt. The archive and dist contain only template outputs, scripts, styles, icon, notices, fonts, stills and films. Only deploy the extracted allowlisted files at the root of a dedicated Pages branch. Never serve the checkout or workspace. Preserve the [media license](../MEDIA_LICENSE.md) and font notice.
