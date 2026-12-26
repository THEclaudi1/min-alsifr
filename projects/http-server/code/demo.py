"""يشغّل الخادم في thread ويضرب عليه بطلبات حقيقية."""
import http.client
import threading
import time

from server import serve

threading.Thread(target=serve, args=(8765,), daemon=True).start()
time.sleep(0.4)                      # نعطي الخادم وقتًا ليسمع


def request(method, path, body=None):
    conn = http.client.HTTPConnection("127.0.0.1", 8765, timeout=3)
    conn.request(method, path, body=body)
    resp = conn.getresponse()
    data = resp.read()
    print(f"--> {method} {path}")
    print(f"<-- {resp.status} {resp.reason}  Content-Type: {resp.getheader('Content-Type')}")
    print("    " + data.decode("utf-8", "replace").strip().replace("\n", "\n    "))
    print()
    conn.close()


request("GET", "/")
request("GET", "/about.html")
request("GET", "/nope.html")
request("GET", "/../server.py")
request("POST", "/")
