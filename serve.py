from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import json
import os


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != '/gkd.json5':
            return self.send_error(404)
        data = Path(__file__).with_name('gkd.json5').read_bytes()
        doc = json.loads(data)
        if doc['id'] != 1832067419 or doc['version'] < 1:
            return self.send_error(500)
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == '__main__':
    host = os.environ.get('GKD_BIND_HOST')
    port = os.environ.get('GKD_PORT', '49731')
    if not host:
        raise SystemExit('GKD_BIND_HOST is required')
    HTTPServer((host, int(port)), Handler).serve_forever()
