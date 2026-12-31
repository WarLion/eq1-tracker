#!/usr/bin/env python3
"""HTTPS mínimo en :8443 sirviendo el folder actual (para Web Bluetooth en Chrome)."""
import http.server, ssl, socketserver, os

PORT = 8443
CERT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eq1.crt")
KEY  = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eq1.key")

class H(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

socketserver.TCPServer.allow_reuse_address = True
with socketserver.TCPServer(("0.0.0.0", PORT), H) as httpd:
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(certfile=CERT, keyfile=KEY)
    httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
    print("HTTPS en https://0.0.0.0:%d" % PORT, flush=True)
    httpd.serve_forever()
