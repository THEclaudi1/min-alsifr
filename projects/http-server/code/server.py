"""خادم HTTP من الصفر: socket + parsing + responses، بلا أي framework."""
import os
import socket
import sys
from email.utils import formatdate

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "public")

# خريطة الامتدادات ← Content-Type
TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
    ".png": "image/png",
}
REASONS = {200: "OK", 403: "Forbidden", 404: "Not Found", 405: "Method Not Allowed"}


def parse_request(raw: bytes):
    """يفكّك الطلب: السطر الأول + الـ headers."""
    text = raw.decode("latin-1")
    lines = text.split("\r\n")
    method, path, version = lines[0].split(" ")
    headers = {}
    for line in lines[1:]:
        if not line:
            break
        key, value = line.split(":", 1)
        headers[key.strip().lower()] = value.strip()
    return method, path, version, headers


def resolve(path: str):
    """يحوّل الـ path إلى ملف داخل public/ ويمنع الخروج منها."""
    path = path.split("?")[0]
    if path == "/":
        path = "/index.html"
    full = os.path.normpath(os.path.join(ROOT, path.lstrip("/")))
    if not full.startswith(ROOT):      # محاولة ../../etc/passwd
        return None
    return full


def build_response(method: str, path: str):
    if method not in ("GET", "HEAD"):
        return 405, b"method not allowed\n", "text/plain; charset=utf-8"
    full = resolve(path)
    if full is None:
        return 403, b"forbidden\n", "text/plain; charset=utf-8"
    if not os.path.isfile(full):
        return 404, b"<h1>404</h1>\n", "text/html; charset=utf-8"
    ext = os.path.splitext(full)[1].lower()
    with open(full, "rb") as f:
        body = f.read()
    return 200, body, TYPES.get(ext, "application/octet-stream")


def handle(conn: socket.socket, addr):
    raw = b""
    while b"\r\n\r\n" not in raw:      # نقرأ حتى نجد نهاية الـ headers
        chunk = conn.recv(4096)
        if not chunk:
            break
        raw += chunk
    if not raw:
        return
    method, path, _version, headers = parse_request(raw)
    status, body, ctype = build_response(method, path)
    head = (
        f"HTTP/1.1 {status} {REASONS[status]}\r\n"
        f"Content-Type: {ctype}\r\n"
        f"Content-Length: {len(body)}\r\n"
        f"Date: {formatdate(usegmt=True)}\r\n"
        f"Connection: close\r\n\r\n"
    )
    conn.sendall(head.encode("latin-1"))
    if method != "HEAD":
        conn.sendall(body)
    print(f'{addr[0]} "{method} {path}" {status} {len(body)}')


def serve(port: int = 8000):
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", port))
    srv.listen(50)
    print(f"listening on http://127.0.0.1:{port}")
    while True:
        conn, addr = srv.accept()
        try:
            handle(conn, addr)
        finally:
            conn.close()


if __name__ == "__main__":
    serve(int(sys.argv[1]) if len(sys.argv) > 1 else 8000)
