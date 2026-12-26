"""مختصر روابط: HTTP + قاعدة بيانات + تحويل counter إلى base62."""
import json
import os
import socket
import sys

from store import KVStore

DB = KVStore(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "links.log"))
ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
BASE = len(ALPHABET)
REASONS = {200: "OK", 302: "Found", 400: "Bad Request", 404: "Not Found", 405: "Method Not Allowed"}


def to_base62(n: int) -> str:
    """62 حرفًا: 0-9 a-z A-Z. رقم صغير ← كود قصير."""
    if n == 0:
        return "0"
    out = ""
    while n:
        n, rem = divmod(n, BASE)
        out = ALPHABET[rem] + out
    return out


def next_id() -> int:
    """العداد محفوظ في قاعدة البيانات، فلا يتكرر بعد restart."""
    current = DB.get("__counter__") or 1000
    nxt = int(current) + 1
    DB.set("__counter__", nxt)
    return nxt


def read_body(conn, headers, already: bytes):
    """قد يصل الجسم مع الـ headers في القراءة نفسها، لذلك نبدأ من already."""
    length = int(headers.get("content-length", "0"))
    body = already[:length]
    while len(body) < length:
        chunk = conn.recv(length - len(body))
        if not chunk:
            break
        body += chunk
    return body


def send(conn, status, body: bytes, ctype="application/json; charset=utf-8", extra=""):
    head = (
        f"HTTP/1.1 {status} {REASONS[status]}\r\n"
        f"Content-Type: {ctype}\r\n"
        f"Content-Length: {len(body)}\r\n"
        f"{extra}"
        "Connection: close\r\n\r\n"
    )
    conn.sendall(head.encode("latin-1") + body)


def handle(conn, addr):
    raw = b""
    while b"\r\n\r\n" not in raw:
        chunk = conn.recv(4096)
        if not chunk:
            return
        raw += chunk
    head_bytes, rest = raw.split(b"\r\n\r\n", 1)
    head_text = head_bytes.decode("latin-1")
    lines = head_text.split("\r\n")
    method, path, _ = lines[0].split(" ")
    headers = {}
    for line in lines[1:]:
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip().lower()] = v.strip()

    if method == "POST" and path == "/api/shorten":
        payload = json.loads(read_body(conn, headers, rest) or b"{}")
        url = (payload.get("url") or "").strip()
        if not url.startswith(("http://", "https://")):
            send(conn, 400, b'{"error":"url must start with http:// or https://"}')
            print(f'POST /api/shorten -> 400')
            return
        code = to_base62(next_id())
        DB.set(code, {"url": url, "hits": 0})
        body = json.dumps({"code": code, "short": f"http://127.0.0.1:8770/{code}", "url": url}).encode()
        send(conn, 200, body)
        print(f'POST /api/shorten -> 200 code={code}')
        return

    if method == "GET" and path.startswith("/api/stats/"):
        code = path.rsplit("/", 1)[-1]
        rec = DB.get(code)
        if not rec:
            send(conn, 404, b'{"error":"not found"}')
            print(f"GET /api/stats/{code} -> 404")
            return
        send(conn, 200, json.dumps({"code": code, **rec}).encode())
        print(f"GET /api/stats/{code} -> 200 hits={rec['hits']}")
        return

    if method == "GET":
        code = path.lstrip("/")
        rec = DB.get(code)
        if not rec:
            send(conn, 404, b"<h1>404</h1>", "text/html; charset=utf-8")
            print(f"GET /{code} -> 404")
            return
        rec["hits"] += 1
        DB.set(code, rec)
        send(conn, 302, b"", "text/plain", extra=f"Location: {rec['url']}\r\n")
        print(f"GET /{code} -> 302 Location: {rec['url']}")
        return

    send(conn, 405, b'{"error":"method not allowed"}')
    print(f"{method} {path} -> 405")


def serve(port=8770):
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", port))
    srv.listen(20)
    print(f"listening on http://127.0.0.1:{port}")
    while True:
        conn, addr = srv.accept()
        try:
            handle(conn, addr)
        except Exception as exc:          # لا نوقف الخادم على طلب سيئ
            print("error:", exc)
        finally:
            conn.close()


if __name__ == "__main__":
    serve(int(sys.argv[1]) if len(sys.argv) > 1 else 8770)
