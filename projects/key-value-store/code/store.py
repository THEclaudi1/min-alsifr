"""قاعدة بيانات مفتاح/قيمة: كل كتابة تُضاف في سطر JSON في نهاية ملف log."""
import json
import os


class KVStore:
    def __init__(self, path="data/store.log"):
        self.path = path
        self.data = {}
        self.read_ops = 0
        self.written_ops = 0
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        self._replay()

    def _replay(self):
        """عند التشغيل نعيد قراءة الـ log لنعود إلى الحالة نفسها."""
        if not os.path.exists(self.path):
            return
        with open(self.path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                self.read_ops += 1
                if rec["op"] == "set":
                    self.data[rec["key"]] = rec["value"]
                elif rec["op"] == "del":
                    self.data.pop(rec["key"], None)

    def _append(self, rec):
        """الكتابة تُضاف في النهاية + fsync حتى لا تضيع عند انقطاع الكهرباء."""
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        self.written_ops += 1

    def set(self, key, value):
        self.data[key] = value
        self._append({"op": "set", "key": key, "value": value})

    def get(self, key, default=None):
        return self.data.get(key, default)

    def delete(self, key):
        if key not in self.data:
            return False
        del self.data[key]
        self._append({"op": "del", "key": key})
        return True

    def keys(self):
        return sorted(self.data)

    def compact(self):
        """نحذف العمليات القديمة: كل مفتاح يبقى في سطر واحد."""
        before = os.path.getsize(self.path)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            for key in self.keys():
                f.write(json.dumps({"op": "set", "key": key, "value": self.data[key]}, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.path)      # replace = استبدال ذري
        return before, os.path.getsize(self.path)
