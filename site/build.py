"""Build an offline, deterministic preview. Python 3.11+, standard library only."""
import argparse, re, json, hashlib, zipfile, html, shutil
from pathlib import Path
base=Path(__file__).resolve().parent
def read(name): return (base/name).read_text(encoding='utf-8')
def sha(b): return hashlib.sha256(b).hexdigest()
def render(zh,urls,public):
    template=read('index.tpl').replace('@guide',read('guide.tpl'))
    targets=urls['public' if public else 'local']
    entry=('[[Publication targets|预定发布地址]] · <a href="@repository">GitHub ↗</a> · <a href="@release">Releases ↗</a>' if public else
           '[[Local preview · See the source README and|本机预览 · 请参阅源码 README 并]] <a href="#tools">[[verify FFmpeg|核验 FFmpeg]] ↓</a>')
    template=template.replace('@entry',entry)
    def phrase(m):
        en,cn=m.groups()
        initial=cn if zh else en
        if m.string[:m.start()].endswith('="'):
            attr=re.search(r'([\w-]+)="$',m.string[:m.start()])[1]
            return f'{initial}" data-en-{attr}="{en}" data-zh-{attr}="{cn}'
        return f'<span class="en">{en}</span><span class="zh">{cn}</span>'
    template=re.sub(r'\[\[([^\]|]+)\|([^\]]+)\]\]',phrase,template)
    settings=dict(**targets,canonical=targets['domain']+('zh.html' if zh else ('' if public else 'index.html')),lang='zh-CN' if zh else 'en',other='index.html' if zh else 'zh.html',
        title='把一张歌单，变成海上的一夜。' if zh else 'Music becomes a place.',
        description='用本地歌单渲染一部音乐驱动的月海影片。' if zh else 'Render a local playlist as a music-driven film of the moon, aurora and sea.',
        gyan=urls['gyan'],winget=urls['winget'])
    for name,v in settings.items():template=template.replace('@'+name,html.escape(v,quote=True))
    if '[[' in template or re.search(r'@[a-z]+',template):raise ValueError("Unresolved copy")
    return template.encode()
def build(root,out,media,public):
    urls=json.loads(read('links.json'))
    assets=json.loads(read('assets.json'))
    names={'ebgaramond-EBGaramond.ttf','ebgaramond-EBGaramond-Italic.ttf','ebgaramond-OFL.txt',
        'emerald.jpg','daybreak.jpg','deep-space.jpg','board.jpg','proof.jpg','Before.jpg','After.jpg','night-web.mp4','motion.mp4'}
    if set(assets)!=names:raise ValueError("Unexpected assets")
    files={name:(base/name).read_bytes() for name in ['mark.svg','sea.css','sea.js']}
    files['LICENSE.txt']=(root/'LICENSE').read_bytes()
    files['MEDIA_LICENSE.txt']=(root/'MEDIA_LICENSE.md').read_bytes()
    files['404.html']=('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                       '<title>StillSea · 404</title><body style="background:#04090e;color:white;text-align:center;padding:15vh 0">'
                       '<h1>StillSea · 404</h1><a style="color:white" href="/StillSea/">Return to sea</a> · '
                       '<a lang="zh-CN" style="color:white" href="/StillSea/zh.html">返回海面</a></body></html>').encode()
    for name,info in assets.items():
        folder=media if name.endswith('.mp4') else root
        src=(folder/info['path']).resolve()
        if not src.is_relative_to(folder) or src.name!=name:raise ValueError(name)
        raw=src.read_bytes()
        if sha(raw)!=info['sha256']:raise ValueError('Changed asset '+name)
        files['assets/'+name]=raw
    for lang in ['index','zh']:files[lang+'.html']=render(lang=='zh',urls,public)
    dest=out/'dist'
    if dest.is_symlink() or (dest.exists() and any(p.relative_to(dest).as_posix() not in files or p.is_symlink() for p in dest.rglob('*') if not p.is_dir() or p.is_symlink())):
        raise ValueError("Use a dedicated output folder")
    archive=out/('StillSea-v0.1.0-Pages.zip' if public else 'StillSea-Local.zip')
    dest.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(archive,'w') as z:
        for n,data in sorted(files.items()):
            f=dest/n
            if not f.resolve().is_relative_to(dest):raise ValueError(n)
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(data)
            z.writestr(zipfile.ZipInfo(n,(2026,12,16,0,0,0)),data,compress_type=zipfile.ZIP_STORED if n.endswith(('.mp4','.jpg')) else zipfile.ZIP_DEFLATED)
    manifest={n:dict(bytes=len(v),sha256=sha(v)) for n,v in sorted(files.items())}
    (out/'files.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
    summary=sha(archive.read_bytes())+'  '+archive.name
    (out/'SHA256SUMS.txt').write_text(summary+'\n',encoding='ascii')
    print(summary,archive.stat().st_size)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--assets',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--media',type=Path,required=True)
    p.add_argument('--public',action='store_true',help='Use intended production metadata. Never uploads.')
    a=p.parse_args()
    build(a.assets.resolve(),a.out.resolve(),a.media.resolve(),a.public)
