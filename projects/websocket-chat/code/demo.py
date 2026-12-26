"""عميل حقيقي بـsocket: ينفّذ الـ handshake بنفسه، ثم يرسل frames ماسكة."""
import base64
import os
import socket
import threading
import time

from chat_server import ChatServer, accept_key, make_client_frame, read_frame


class RawClient:
    def __init__(self, name, port=8790):
        self.name = name
        self.sock = socket.create_connection(("127.0.0.1", port), timeout=3)
        self.key = base64.b64encode(os.urandom(16)).decode()
        req = (
            "GET /chat HTTP/1.1\r\n"
            f"Host: 127.0.0.1:{port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {self.key}\r\n"
            "Sec-WebSocket-Version: 13\r\n"
            f"X-Name: {name}\r\n\r\n"
        )
        self.sock.sendall(req.encode())
        raw = b""
        while b"\r\n\r\n" not in raw:
            raw += self.sock.recv(4096)
        head = raw.decode("latin-1")
        self.status = head.split("\r\n")[0]
        expected = accept_key(self.key)
        self.accept_ok = f"Sec-WebSocket-Accept: {expected}" in head
        print(f"[{name}] {self.status} | accept key correct: {self.accept_ok}")

    def send(self, text):
        self.sock.sendall(make_client_frame(text))

    def receive(self, timeout=2):
        self.sock.settimeout(timeout)
        opcode, payload = read_frame(self.sock)
        return payload.decode()


server = ChatServer(8790)
server.start()
time.sleep(0.3)

a = RawClient("مروان")
b = RawClient("سلمى")
time.sleep(0.2)

a.send("مرحبًا، هل تسمعني؟")
print(f"[مروان يستقبل] {a.receive()}")
print(f"[سلمى يستقبل] {b.receive()}")
b.send("أسمعك جيدًا 👋")
print(f"[سلمى يستقبل] {b.receive()}")
print(f"[مروان يستقبل] {a.receive()}")

# ping/pong: نتأكد أن الخادم يرد
a.sock.sendall(bytes([0x89, 0x80]) + os.urandom(4))   # ping ماسك وفارغ
opcode, payload = read_frame(a.sock)
print(f"[مروان] ping -> opcode {opcode} (10 = pong)")

# close
a.sock.sendall(bytes([0x88, 0x80]) + os.urandom(4))
time.sleep(0.2)
print("history on server:", server.history)
