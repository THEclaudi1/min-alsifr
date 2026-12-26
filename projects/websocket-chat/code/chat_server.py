"""WebSocket من الصفر: handshake + frames + broadcast."""
import base64
import hashlib
import os
import socket
import struct
import threading

GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"   # ثابت في RFC 6455


def accept_key(client_key: str) -> str:
    """جواب الـ handshake: SHA1(key + GUID) ثم base64."""
    digest = hashlib.sha1((client_key + GUID).encode()).digest()
    return base64.b64encode(digest).decode()


def read_exact(sock: socket.socket, n: int) -> bytes:
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("peer closed")
        buf += chunk
    return buf


def read_frame(sock: socket.socket):
    """نقرأ frame كاملًا: بايتا headers + length + mask + payload."""
    b1, b2 = read_exact(sock, 2)
    opcode = b1 & 0x0F
    masked = b2 >> 7
    length = b2 & 0x7F
    if length == 126:
        length = struct.unpack(">H", read_exact(sock, 2))[0]
    elif length == 127:
        length = struct.unpack(">Q", read_exact(sock, 8))[0]
    mask = read_exact(sock, 4) if masked else b""
    payload = bytearray(read_exact(sock, length))
    if masked:                              # الـ frame الماسكي وحده يُفكّ
        for i in range(length):
            payload[i] ^= mask[i % 4]
    return opcode, bytes(payload)


def make_frame(payload, opcode: int = 1) -> bytes:
    """frame من الخادم: بلا mask (العميل وحده يماسك)."""
    data = payload.encode() if isinstance(payload, str) else payload
    head = bytes([0x80 | opcode])
    n = len(data)
    if n < 126:
        head += bytes([n])
    elif n < 65536:
        head += bytes([126]) + struct.pack(">H", n)
    else:
        head += bytes([127]) + struct.pack(">Q", n)
    return head + data


def make_client_frame(payload: str) -> bytes:
    """frame من العميل: mask إجباري."""
    data = payload.encode()
    mask = os.urandom(4)
    head = bytes([0x81])
    n = len(data)
    if n < 126:
        head += bytes([0x80 | n])
    else:
        head += bytes([0x80 | 126]) + struct.pack(">H", n)
    masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
    return head + mask + masked


class ChatServer:
    def __init__(self, port=8790):
        self.port = port
        self.clients = {}
        self.lock = threading.Lock()
        self.history = []

    def start(self):
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("127.0.0.1", self.port))
        srv.listen(10)
        print(f"ws server listening on ws://127.0.0.1:{self.port}")
        threading.Thread(target=self._accept_loop, args=(srv,), daemon=True).start()

    def _accept_loop(self, srv):
        while True:
            conn, addr = srv.accept()
            threading.Thread(target=self._handshake, args=(conn, addr), daemon=True).start()

    def _handshake(self, conn, addr):
        raw = b""
        while b"\r\n\r\n" not in raw:
            chunk = conn.recv(4096)
            if not chunk:
                conn.close()
                return
            raw += chunk
        lines = raw.decode("utf-8", "replace").split("\r\n")
        headers = {}
        for line in lines[1:]:
            if ":" in line:
                k, v = line.split(":", 1)
                headers[k.strip().lower()] = v.strip()
        key = headers.get("sec-websocket-key")
        if headers.get("upgrade", "").lower() != "websocket" or not key:
            conn.sendall(b"HTTP/1.1 400 Bad Request\r\n\r\n")
            conn.close()
            return
        response = (
            "HTTP/1.1 101 Switching Protocols\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Accept: {accept_key(key)}\r\n\r\n"
        )
        conn.sendall(response.encode())
        name = headers.get("x-name", addr[1])
        with self.lock:
            self.clients[name] = conn
            for line in self.history:            # ما فات يصل إلى العضو الجديد
                conn.sendall(make_frame(line))
        print(f"[server] {name} joined ({len(self.clients)} online)")
        self._pump(name, conn)

    def _pump(self, name, conn):
        try:
            while True:
                opcode, payload = read_frame(conn)
                if opcode == 8:                  # close
                    break
                if opcode == 9:                  # ping -> pong
                    conn.sendall(make_frame(payload, opcode=10))
                    continue
                if opcode == 1:
                    text = payload.decode()
                    line = f"{name}: {text}"
                    with self.lock:
                        self.history.append(line)
                    print(f"[server] broadcast {line!r}")
                    self.broadcast(line)
        except (ConnectionError, OSError):
            pass
        finally:
            with self.lock:
                self.clients.pop(name, None)
            conn.close()
            print(f"[server] {name} left ({len(self.clients)} online)")

    def broadcast(self, line: str):
        data = make_frame(line)
        with self.lock:
            dead = []
            for name, sock in self.clients.items():
                try:
                    sock.sendall(data)
                except OSError:
                    dead.append(name)
            for name in dead:
                self.clients.pop(name, None)
