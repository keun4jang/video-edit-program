# 편집기 서버: editor/ 폴더를 보여주고, 고친 내용을 edits.json 에 저장한다 (이 컴퓨터 안에서만 접속 가능)
import http.server, json, os, shutil, time, webbrowser, sys
W = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(W, 'editor'); EDITS = os.path.join(W, 'edits.json'); PORT = int(os.environ.get('PORT', 8765))
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def log_message(self, *a): pass
    def end_headers(self):
        if not self.path.startswith('/clips/'): self.send_header('Cache-Control', 'no-store')
        super().end_headers()
    def do_GET(self):
        if self.path.split('?')[0] == '/edits':
            b = open(EDITS, 'rb').read() if os.path.exists(EDITS) else b'{}'
            self.send_response(200); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b); return
        p = self.translate_path(self.path.split('?')[0]); rg = self.headers.get('Range')
        if rg and os.path.isfile(p) and rg.startswith('bytes='):       # 영상 위치 이동을 위한 부분 전송
            size = os.path.getsize(p); a, _, b = rg[6:].partition('-'); a = int(a or 0); b = min(int(b) if b else size - 1, size - 1)
            if a >= size: self.send_error(416); return
            self.send_response(206); self.send_header('Content-Type', self.guess_type(p)); self.send_header('Accept-Ranges', 'bytes')
            self.send_header('Content-Range', f'bytes {a}-{b}/{size}'); self.send_header('Content-Length', str(b - a + 1)); self.end_headers()
            with open(p, 'rb') as f:
                f.seek(a); left = b - a + 1
                try:
                    while left > 0:
                        buf = f.read(min(65536, left))
                        if not buf: break
                        self.wfile.write(buf); left -= len(buf)
                except (ConnectionError, OSError): pass
            return
        super().do_GET()
    def do_POST(self):
        if self.path != '/save': self.send_error(404); return
        d = json.loads(self.rfile.read(int(self.headers['Content-Length'])).decode('utf-8'))
        if os.path.exists(EDITS): shutil.copy(EDITS, EDITS + '.bak')
        json.dump(d, open(EDITS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        self.send_response(200); self.send_header('Content-Length', '2'); self.end_headers(); self.wfile.write(b'ok')
if __name__ == '__main__':
    s = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), H); print(f'편집기: http://localhost:{PORT}  (이 창을 닫으면 편집기가 꺼집니다)', flush=True)
    if '--open' in sys.argv: webbrowser.open(f'http://localhost:{PORT}')
    s.serve_forever()
