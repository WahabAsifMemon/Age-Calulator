#!/usr/bin/env python3
import os
import sys
import json
import errno
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse

HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "0"))

class LoggingHandler(BaseHTTPRequestHandler):
    def _log_request(self, body: bytes):
        content_type = self.headers.get('Content-Type', '')
        log_entry = {
            "remote_addr": self.client_address[0],
            "method": self.command,
            "path": self.path,
            "headers": {k: v for k, v in self.headers.items()},
            "content_length": int(self.headers.get('Content-Length') or 0),
        }
        if body:
            try:
                if 'application/json' in content_type:
                    log_entry["body"] = json.loads(body.decode('utf-8'))
                else:
                    log_entry["body"] = body.decode('utf-8', errors='replace')
            except Exception:
                log_entry["body_base64"] = body.hex()
        print(json.dumps(log_entry, ensure_ascii=False))
        sys.stdout.flush()

    def _send_ok(self):
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(b'{"status":"ok"}')

    def do_GET(self):
        self._log_request(body=b"")
        self._send_ok()

    def do_POST(self):
        length = int(self.headers.get('Content-Length') or 0)
        body = self.rfile.read(length) if length > 0 else b""
        self._log_request(body=body)
        self._send_ok()

    def log_message(self, format, *args):
        # Suppress default logging; we log JSON above
        return


def run():
    server_address = (HOST, PORT)
    try:
        httpd = HTTPServer(server_address, LoggingHandler)
    except OSError as e:
        # If a fixed PORT was requested but it's busy, fallback to ephemeral
        if getattr(e, 'errno', None) in (errno.EADDRINUSE, 98) and PORT != 0:
            httpd = HTTPServer((HOST, 0), LoggingHandler)
        else:
            raise
    actual_port = httpd.server_port
    print(json.dumps({"event":"server_started", "host": HOST, "port": actual_port}))
    sys.stdout.flush()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
        print(json.dumps({"event":"server_stopped"}))
        sys.stdout.flush()

if __name__ == '__main__':
    run()
