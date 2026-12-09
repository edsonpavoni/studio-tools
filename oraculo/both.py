#!/usr/bin/env python3
"""
both.py: http and https on the same port, the studio standard since 2026-10-27 (Edson: "lets make https a standard
for the tools"). Lifted from cravado's _BothMixin (studio/cravado/server.py), same behaviour exactly: a connection whose
first byte is 0x16 (a TLS ClientHello) is wrapped with the studio's certificate (certs/cert.pem + key.pem beside this
file, mkcert, trusted by the iPad and the iPhone); anything else stays plain http, so every old link, embed and script
keeps working. No certificate on disk = plain http only.

In a tool's server:
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "oraculo"))   # depth to studio/oraculo
    from both import BothServer          # in place of http.server.ThreadingHTTPServer
    # or: class Server(BothMixin, http.server.ThreadingHTTPServer): ...
    # or: serve_both(Handler, 8801)

A static folder (in place of `python3 -m http.server N --bind 0.0.0.0`):
    python3 studio/oraculo/both.py --port N [--dir FOLDER] [--bind 0.0.0.0]
"""
import argparse
import functools
import http.server
import pathlib
import socket as _socket
import ssl as _ssl

CERTS = pathlib.Path(__file__).resolve().parent / "certs"


def tls_context():
    cert, key = CERTS / "cert.pem", CERTS / "key.pem"
    if not (cert.is_file() and key.is_file()):
        return None
    ctx = _ssl.SSLContext(_ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(str(cert), str(key))
    return ctx


class BothMixin:
    tls = tls_context()

    def finish_request(self, request, client_address):
        wrapped = None
        if self.tls is not None:
            try:
                request.settimeout(10)
                if request.recv(1, _socket.MSG_PEEK) == b"\x16":
                    request = wrapped = self.tls.wrap_socket(request, server_side=True)
                request.settimeout(None)
            except (OSError, _ssl.SSLError):
                return                      # a bad handshake or a silent client: drop it, the server goes on
        try:
            super().finish_request(request, client_address)
        finally:
            if wrapped is not None:
                try: wrapped.close()
                except OSError: pass


class BothServer(BothMixin, http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def serve_both(handler_class, port, bind="0.0.0.0"):
    """Serve handler_class on bind:port, http and https alike, until killed."""
    srv = BothServer((bind, port), handler_class)
    print("%s on http%s://edsons-macbook-pro.local:%d/" % (handler_class.__name__, "(s)" if srv.tls else "", port), flush=True)
    srv.serve_forever()


def cli():
    ap = argparse.ArgumentParser(description="serve a folder over http and https on one port")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--dir", default=".")
    ap.add_argument("--bind", default="0.0.0.0")
    a = ap.parse_args()
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(pathlib.Path(a.dir).resolve()))
    handler.__name__ = pathlib.Path(a.dir).resolve().name
    serve_both(handler, a.port, a.bind)


if __name__ == "__main__":
    cli()
