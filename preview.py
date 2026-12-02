"""Serve the editable app files on localhost. Run with Python 3."""
import argparse
import base64
import hashlib
import io
import json
import re
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

STATIC = Path(__file__).resolve().parent / 'app'
PATHS = json.loads((STATIC / 'live-build.json').read_text())['paths']
ORIGINALS = {path: name for name, path in PATHS.items()}
PAGES = {p.stem for p in STATIC.glob('*.html')}
TAG = re.compile(r'<(?:script|link|img)\b[^>]*>', re.I)
ASSET = re.compile(r'\b(src|href)="([^"]+)"')
MAP = re.compile(r'(<script type="application/json" id="gs-asset-map">)[^<]*(</script>)')


def local_tag(match):
    tag = match[0]
    asset = ASSET.search(tag)
    if not asset:
        return tag
    name = ORIGINALS.get(asset[2].lstrip('/'))
    if not name:
        return tag
    tag = tag[:asset.start(2)] + '/' + name + tag[asset.end(2):]
    if 'integrity=' in tag:
        digest = hashlib.sha256((STATIC / name).read_bytes()).digest()
        integrity = base64.b64encode(digest).decode()
        tag = re.sub(r'integrity="[^"]+"', f'integrity="sha256-{integrity}"', tag)
    return tag


class Preview(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC), **kwargs)

    def send_head(self):
        path = urlsplit(self.path).path
        if path == '/':
            name = 'index'
        else:
            name = path.strip('/').removesuffix('.html')
        if name not in PAGES:
            return super().send_head()
        html = (STATIC / (name + '.html')).read_text()
        # The local preview loads the editable sources. The packaged HTML on disk
        # retains the production asset paths and integrity values.
        html = TAG.sub(local_tag, html)
        dev_map = {key: key for key in PATHS}
        html = MAP.sub(lambda m: m[1] + json.dumps(dev_map) + m[2], html)
        data = html.encode()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        return io.BytesIO(data)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8000)
    args = parser.parse_args()
    with ThreadingHTTPServer(('127.0.0.1', args.port), Preview) as server:
        print(f'Open http://127.0.0.1:{args.port}/app', flush=True)
        server.serve_forever()
