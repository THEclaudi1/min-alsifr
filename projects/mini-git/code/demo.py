"""جولة كاملة: init، وأول commit، وتعديل، و commit ثانٍ، و log، ورجوع إلى النسخة الأولى."""
import os
import shutil
import tempfile

import mygit

work = tempfile.mkdtemp()
os.chdir(work)
print("workdir:", work, "\n")

mygit.init()
with open("hello.txt", "w", encoding="utf-8") as f:
    f.write("النسخة الأولى\n")
with open("notes.md", "w", encoding="utf-8") as f:
    f.write("# ملاحظات\n- git يخزّن objects\n")

mygit.add(["hello.txt", "notes.md"])
mygit.status()
mygit.commit("أول commit")
first = mygit.head_commit()

with open("hello.txt", "w", encoding="utf-8") as f:
    f.write("النسخة الثانية، فيها تعديل\n")
mygit.add(["hello.txt"])
mygit.commit("عدّلت الترحيب")

print("\n-- log --")
mygit.log()

print("-- ls-tree لأول commit --")
mygit.ls_tree(first)

print("\n-- نعيد hello.txt إلى النسخة الأولى --")
mygit.checkout(first)
print("hello.txt الآن:", open("hello.txt", encoding="utf-8").read().strip())

print("\n-- objects في .mygit --")
count = 0
for root, _dirs, files in os.walk(".mygit/objects"):
    count += len(files)
print(f"{count} object، الحجم الكلي:", sum(
    os.path.getsize(os.path.join(r, f)) for r, _d, fs in os.walk(".mygit/objects") for f in fs), "بايت")
os.chdir("/")
shutil.rmtree(work)
