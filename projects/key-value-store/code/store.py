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
        """عند التشغيل نعيد قراءة الـ log لنعود إلى الحالة نفسها.

        السجل الأخير قد يكون مقطوعًا إذا انقطع البرنامج في منتصف الكتابة.
        نُهمل ذلك الجزء وحده ونقصّ الملف عنده قبل أي كتابة جديدة، أما سجل
        تالف في وسط الملف فيُرفع خطأ، لأن إسقاطه يعني فقدان بيانات بصمت.
        """
        if not os.path.exists(self.path):
            return
        with open(self.path, "rb") as f:
            raw = f.read()
        if not raw:
            return

        # نعمل على البايتات لا على النص: الانقطاع قد يقع في منتصف حرف UTF-8.
        complete = raw
        if not raw.endswith(b"\n"):
            cut = raw.rfind(b"\n") + 1
            head, tail = raw[:cut], raw[cut:]
            complete = head
            if tail.strip():
                try:
                    json.loads(tail.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    pass                        # سجل أخير مقطوع: يبقى مهملًا
                else:
                    complete = raw              # سجل كامل، لكن بلا سطر جديد في آخره

        for number, line in enumerate(complete.split(b"\n"), 1):
            if not line.strip():
                continue
            try:
                rec = json.loads(line.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                raise ValueError(f"سجل تالف في السطر {number} من {self.path}: {error}") from error
            self.read_ops += 1
            if rec["op"] == "set":
                self.data[rec["key"]] = rec["value"]
            elif rec["op"] == "del":
                self.data.pop(rec["key"], None)

        # نُصلح الملف الآن: بلا سجل مقطوع، وينتهي بسطر جديد حتى لا تُلصق
        # الكتابة التالية بسجل قديم.
        fixed = complete if complete.endswith(b"\n") or not complete else complete + b"\n"
        if fixed != raw:
            with open(self.path, "wb") as f:
                f.write(fixed)
                f.flush()
                os.fsync(f.fileno())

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
