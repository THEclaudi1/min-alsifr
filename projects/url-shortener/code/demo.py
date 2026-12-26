"""يشغّل الخادم ويرسل طلبات حقيقية: shorten، redirect، stats، 404."""
import http.client
import json
import os
import shutil
import tempfile
import threading
import time

work = tempfile.mkdtemp()
os.environ["SHORTENER_DATA"] = work

import store
import shortener

shortener.DB = store.KVStore(os.path.join(work, "links.log"))
threading.Thread(target=shortener.serve, args=(8770,), daemon=True).start()
time.sleep(0.4)


def call(method, path, payload=None):
    conn = http.client.HTTPConnection("127.0.0.1", 8770, timeout=3)
    body = json.dumps(payload).encode() if payload is not None else None
    headers = {"Content-Type": "application/json"} if body else {}
    conn.request(method, path, body=body, headers=headers)
    resp = conn.getresponse()
    data = resp.read().decode()
    print(f"--> {method} {path}")
    print(f"<-- {resp.status} {resp.reason} Location={resp.getheader('Location')}")
    if data:
        print("    " + data)
    print()
    conn.close()
    return resp.status


url = "https://example.com/blog/2026/12/how-http-works?utm_source=newsletter&utm_campaign=launch"
conn = http.client.HTTPConnection("127.0.0.1", 8770, timeout=3)
conn.request("POST", "/api/shorten", body=json.dumps({"url": url}).encode(),
             headers={"Content-Type": "application/json"})
resp = conn.getresponse()
body = json.loads(resp.read())
conn.close()
print("--> POST /api/shorten")
print(f"<-- {resp.status} {body}")
code = body["code"]
print()

call("GET", "/" + code)
call("GET", "/" + code)
call("GET", "/api/stats/" + code)
call("POST", "/api/shorten", {"url": "ftp://nope"})
call("GET", "/zzzz")
shutil.rmtree(work)
