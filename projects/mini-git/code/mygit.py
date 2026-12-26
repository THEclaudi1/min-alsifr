"""git مصغّر: objects مسمّاة بـsha1 + index + commits + branches."""
import hashlib
import json
import os
import sys
import time
import zlib

GITDIR = ".mygit"


# ---------- الطبقة الأساسية: objects ----------

def repo_path(*parts):
    return os.path.join(GITDIR, *parts)


def init():
    for d in ("objects", "refs/heads"):
        os.makedirs(repo_path(d), exist_ok=True)
    if not os.path.exists(repo_path("HEAD")):
        with open(repo_path("HEAD"), "w") as f:
            f.write("ref: refs/heads/main\n")
    if not os.path.exists(repo_path("index")):
        with open(repo_path("index"), "w") as f:
            json.dump({}, f)
    print("تم إنشاء repository فارغ في .mygit")


def hash_object(kind: str, data: bytes) -> str:
    """الاسم = sha1(header + المحتوى). الـ header فيه النوع والطول."""
    store = f"{kind} {len(data)}".encode() + b"\0" + data
    digest = hashlib.sha1(store).hexdigest()
    path = repo_path("objects", digest[:2], digest[2:])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path):
        with open(path, "wb") as f:
            f.write(zlib.compress(store))     # مضغوط ليأخذ مساحة أقل
    return digest


def read_object(digest: str):
    path = repo_path("objects", digest[:2], digest[2:])
    with open(path, "rb") as f:
        raw = zlib.decompress(f.read())
    header, _, body = raw.partition(b"\0")
    kind, _size = header.decode().split(" ")
    return kind, body


# ---------- index (المنطقة الوسطية) ----------

def load_index():
    with open(repo_path("index")) as f:
        return json.load(f)


def save_index(index):
    with open(repo_path("index"), "w") as f:
        json.dump(index, f, indent=2)


def add(paths):
    index = load_index()
    for path in paths:
        if not os.path.isfile(path):
            print(f"لم أجد {path}")
            continue
        with open(path, "rb") as f:
            digest = hash_object("blob", f.read())
        index[path] = digest
        print(f"add {path} -> blob {digest[:10]}")
    save_index(index)


def status():
    index = load_index()
    print("staged:")
    for path, digest in sorted(index.items()):
        print(f"  {path} {digest[:10]}")
    print("غير staged (موجود على القرص وليس في الـ index):")
    for name in sorted(os.listdir(".")):
        if os.path.isfile(name) and name not in index and not name.startswith("."):
            print(f"  {name}")


# ---------- commits ----------

def head_commit():
    with open(repo_path("HEAD")) as f:
        ref = f.read().strip().split(" ")[1]
    path = repo_path(ref)
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return f.read().strip() or None


def commit(message: str):
    index = load_index()
    if not index:
        print("لا يوجد ما يُعمل له commit")
        return
    tree_data = json.dumps(index, sort_keys=True).encode()
    tree = hash_object("tree", tree_data)
    parent = head_commit()
    payload = {
        "tree": tree,
        "parent": parent,
        "message": message,
        "time": int(time.time()),
        "author": "you <you@example.com>",
    }
    digest = hash_object("commit", json.dumps(payload, sort_keys=True).encode())
    with open(repo_path("HEAD")) as f:
        ref = f.read().strip().split(" ")[1]
    with open(repo_path(ref), "w") as f:
        f.write(digest + "\n")
    print(f"[main {digest[:7]}] {message}  (parent {parent[:7] if parent else '-'})")


def log():
    digest = head_commit()
    while digest:
        kind, body = read_object(digest)
        data = json.loads(body)
        stamp = time.strftime("%Y-%m-%d %H:%M", time.localtime(data["time"]))
        print(f"commit {digest}")
        print(f"Date:   {stamp}")
        print(f"tree:   {data['tree'][:10]}")
        print(f"\n    {data['message']}\n")
        digest = data["parent"]


def ls_tree(digest: str):
    kind, body = read_object(digest)
    if kind == "commit":
        digest = json.loads(body)["tree"]
        kind, body = read_object(digest)
    for path, blob in sorted(json.loads(body).items()):
        print(f"{blob[:10]}  {path}")


def cat_file(digest: str):
    kind, body = read_object(digest)
    print(f"type: {kind}  size: {len(body)}")
    print(body.decode("utf-8", "replace"))


def checkout(digest: str):
    """نعيد ملفات commit معيّن إلى القرص."""
    kind, body = read_object(digest)
    if kind == "commit":
        digest = json.loads(body)["tree"]
        kind, body = read_object(digest)
    files = json.loads(body)
    for path, blob in files.items():
        blob_kind, content = read_object(blob)
        with open(path, "wb") as f:
            f.write(content)
        print(f"restored {path} ({blob_kind} {blob[:7]})")


def main(argv):
    if not argv:
        print("commands: init | add <files> | status | commit -m <msg> | log | cat-file <hash> | ls-tree <hash> | checkout <hash>")
        return
    cmd = argv[0]
    if cmd == "init":
        init()
    elif cmd == "add":
        add(argv[1:])
    elif cmd == "status":
        status()
    elif cmd == "commit":
        message = " ".join(argv[2:]) if len(argv) > 2 and argv[1] == "-m" else "no message"
        commit(message)
    elif cmd == "log":
        log()
    elif cmd == "cat-file":
        cat_file(argv[1])
    elif cmd == "ls-tree":
        ls_tree(argv[1])
    elif cmd == "checkout":
        checkout(argv[1])
    else:
        print(f"command غير معروف: {cmd}")


if __name__ == "__main__":
    main(sys.argv[1:])
