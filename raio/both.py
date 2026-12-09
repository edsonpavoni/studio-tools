"""raio · both.py — http AND https on the same port for raio's servers (board :8877, eye :8878), 2026-10-27,
Edson: "lets make https a standard for the tools". Cravado's _BothMixin: a connection whose first byte is 0x16
(a TLS ClientHello) is wrapped with studio/oraculo/certs; anything else stays plain http, so old links keep working.
No certificate on disk = plain http only. Taken from studio/oraculo/both.py when it exists.

    class Server(BothMixin, ThreadingHTTPServer): ...      # srv.tls is None when serving http only
"""
import sys
from pathlib import Path

try:                                                    # the studio's own copy, loaded by path: its module name clashes with this one
    import importlib.util as _iu
    _spec = _iu.spec_from_file_location("oraculo_both", Path(__file__).resolve().parents[1] / "oraculo" / "both.py")
    _mod = _iu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
    BothMixin = _mod.BothMixin
except Exception:
    import socket as _socket, ssl as _ssl
    _CERTS = Path(__file__).resolve().parents[1] / "oraculo" / "certs"
    def _tls_context():
        cert, key = _CERTS / "cert.pem", _CERTS / "key.pem"
        if not (cert.is_file() and key.is_file()):
            return None
        ctx = _ssl.SSLContext(_ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(str(cert), str(key))
        return ctx
    class BothMixin:
        tls = _tls_context()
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
