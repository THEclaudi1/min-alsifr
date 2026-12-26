"""نسخة صغيرة من KV store الخاص بالمشروع 2: log + replay."""
import json
import os


class KVStore:
    def __init__(self, path="data/links.log"):
        self.path = path
        self.data = {}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        rec = json.loads(line)
                        self.data[rec["key"]] = rec["value"]

    def set(self, key, value):
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        self.data[key] = value
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"key": key, "value": value}, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def get(self, key):
        return self.data.get(key)
