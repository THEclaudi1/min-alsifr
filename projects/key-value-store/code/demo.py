"""سيناريو: كتابة، قراءة، حذف، انهيار (crash)، ثم compaction."""
import os
import shutil
import tempfile

from store import KVStore

work = tempfile.mkdtemp()
path = os.path.join(work, "store.log")

db = KVStore(path)
db.set("user:1", {"name": "مروان", "city": "فاس"})
db.set("user:2", {"name": "سلمى", "city": "الرباط"})
db.set("counter", 41)
db.set("counter", 42)                    # overwrite
db.delete("user:2")
print("بعد الكتابات:", db.keys())

print("\n-- الملف على القرص --")
print(open(path, encoding="utf-8").read().strip())

print("\n-- انهيار: نفتح الملف من جديد --")
db2 = KVStore(path)
print("keys:", db2.keys())
print("user:1 =", db2.get("user:1"))
print("counter =", db2.get("counter"), "| user:2 =", db2.get("user:2"))

print("\n-- compaction --")
before, after = db2.compact()
print(f"الحجم قبل: {before} بايت | بعد: {after} بايت")
print(open(path, encoding="utf-8").read().strip())
shutil.rmtree(work)
