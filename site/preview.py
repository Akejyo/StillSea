"""Loopback-only static preview with MP4 byte ranges and optional JSONL access log."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlsplit,unquote
from pathlib import Path
import argparse, re, json, time, threading
p=argparse.ArgumentParser()
p.add_argument('folder',type=Path)
p.add_argument('--port',type=int,default=49375)
p.add_argument('--log',type=Path)
p.add_argument('--check-page',type=Path,help='Temporary regression fixture outside the site')
p.add_argument('--fail-video',action='store_true')
opt=p.parse_args()
base=opt.folder.resolve()
assert (base/'index.html').is_file() and (base/'assets/emerald.jpg').is_file()
files={f.relative_to(base).as_posix():f for f in base.rglob('*') if f.is_file() and f.resolve().is_relative_to(base) and f.suffix in {'.html','.js','.css','.svg','.jpg','.ttf','.txt','.mp4'}}
if opt.check_page:files['qa.html']=opt.check_page
mutex=threading.Lock()
class Preview(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
 def send_head(self):
    url=unquote(urlsplit(self.path).path)
    if self.headers.get('Host') not in ('127.0.0.1:'+str(opt.port),'localhost:'+str(opt.port)):return self.send_error(403)
    if url=='/StillSea':
        self.send_response(301)
        self.send_header('Location','/StillSea/')
        self.end_headers()
        return
    n=(url[10:] if url.startswith('/StillSea/') else url[1:]) or 'index.html'
    missing=n not in files
    if missing:n='404.html'
    if n not in files or opt.fail_video and n.endswith('.mp4'):return self.send_error(404)
    f=files[n]
    if not f.resolve().is_relative_to(base) and n!='qa.html':return self.send_error(403)
    size=f.stat().st_size
    span=re.fullmatch(r'bytes=(\d*)-(\d*)',self.headers.get('Range',''))
    start,end=0,size-1
    if span:
        if span[1]:start,end=int(span[1]),min(end,int(span[2] or end))
        else:start=max(size-int(span[2] or 0),0)
    if start>end:
        self.send_response(416)
        self.send_header('Content-Range','bytes */'+str(size))
        self.end_headers()
        return
    self.left=end-start+1
    mime={'.mp4':'video/mp4','.js':'text/javascript','.css':'text/css','.ttf':'font/ttf','.svg':'image/svg+xml'}.get(f.suffix,self.guess_type(str(f)))
    self.item=dict(at=time.time(),path=url,status=404 if missing else 206 if span else 200,first=start,last=end,mime=mime)
    self.send_response(self.item['status'])
    self.send_header('Accept-Ranges','bytes')
    if span:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
    self.send_header('Content-Type',mime)
    self.send_header('Content-Length',str(self.left))
    self.send_header('Cache-Control','no-cache' if f.suffix in {'.html','.js','.css'} else 'private, max-age=600')
    self.send_header('X-Content-Type-Options','nosniff')
    self.send_header('Referrer-Policy','no-referrer')
    self.end_headers()
    fd=f.open('rb')
    fd.seek(start)
    return fd
 def copyfile(self,src,out):
    sent=0
    try:
        while self.left:
            b=src.read(min(65536,self.left))
            if not b:break
            out.write(b)
            self.left-=len(b)
            sent+=len(b)
    except ConnectionError:pass
    finally:
        if opt.log:
            with mutex,opt.log.open('a',encoding='utf8') as log:print(json.dumps(dict(self.item,bytes=sent)),file=log)
with ThreadingHTTPServer(('127.0.0.1',opt.port),Preview) as server:
    print('http://127.0.0.1:%d/StillSea/'%opt.port,flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
