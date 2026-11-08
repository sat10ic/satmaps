"""Serve existing built MARKET plus the exact source FlowPanel QA bundle.

No protected ports/processes, environment files, or authentication files used.
"""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[3]
PREVIEW = ROOT / 'design/agent_briefs/_preview_flowp1_panel'


class Handler(SimpleHTTPRequestHandler):
    def translate_path(self, url):
        p = unquote(urlsplit(url).path).lstrip('/')
        if '..' in Path(p).parts or any(x.startswith('.env') or 'auth' in x.lower() for x in Path(p).parts):
            return str(ROOT / 'design/agent_briefs/_not_served_flowp1')
        if p in ('flowp1.js', 'flowp1.css'):
            return str(ROOT / 'design/agent_briefs/_preview_flowp1_panel' / p)
        if p.startswith('data/'):
            return str(ROOT / 'web/public' / p)
        return str(ROOT / 'web/dist' / p)

    def do_GET(self):
        if urlsplit(self.path).path == '/panel.html':
            body = (ROOT / 'web/dist/index.html').read_text(encoding='utf-8')
            import re
            body = re.sub(r'<script\b[^>]*>.*?</script>', '', body, flags=re.S)
            body = body.replace('<div id="root"></div>', '<main class="sm-root mm-root"><h1 style="margin:20px">MARKET — flow panel preview</h1><div class="mm-scroll"></div></main>')
            body = body.replace('</head>', '<link rel="stylesheet" href="/flowp1.css"></head>')
            body = body.replace('</body>', '<script defer src="/flowp1.js"></script></body>')
            raw = body.encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        if urlsplit(self.path).path in ('/', '/index.html'):
            body = (ROOT / 'web/dist/index.html').read_text(encoding='utf-8')
            body = body.replace('</head>', '<link rel="stylesheet" href="/flowp1.css"></head>')
            body = body.replace('</body>', '<script defer src="/flowp1.js"></script></body>')
            raw = body.encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        super().do_GET()


if __name__ == '__main__':
    import argparse
    import threading
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=5207)
    ap.add_argument('--seconds', type=int, default=480)
    a = ap.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', a.port), Handler)
    timer = threading.Timer(min(a.seconds, 540), server.shutdown)
    timer.daemon = True
    timer.start()
    print(f'FLOW static MARKET preview on http://127.0.0.1:{a.port}; source panel adapter', flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()
