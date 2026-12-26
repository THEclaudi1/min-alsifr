"""ثلاثة workers وخمس مهام: عادية، وتفشل مرة، وتفشل دائمًا، ومؤجلة."""
import os
import shutil
import tempfile
import time

from queue import JobQueue, Worker

work = tempfile.mkdtemp()
q = JobQueue(os.path.join(work, "queue.jsonl"))
attempts = {}


def handler(job):
    name = job["name"]
    attempts[name] = attempts.get(name, 0) + 1
    if name == "send-email" and attempts[name] == 1:
        raise RuntimeError("SMTP timeout")
    if name == "resize-video":
        raise RuntimeError("ffmpeg not installed")
    if name == "charge-card":
        time.sleep(0.05)
        return "charged 199 MAD"
    return "done"


q.enqueue("charge-card", {"order": 1041})
q.enqueue("send-email", {"to": "client@example.com"})
q.enqueue("resize-video", {"file": "promo.mp4"})
q.enqueue("send-email", {"to": "second@example.com"})
q.enqueue("charge-card", {"order": 1042}, delay=0.5)     # مؤجلة

workers = [Worker(q, handler, f"worker-{i}") for i in range(3)]
for w in workers:
    w.start()

deadline = time.time() + 4
while time.time() < deadline and (q.size() or any(w.is_alive() for w in workers)):
    if q.size() == 0:
        time.sleep(0.3)
        if q.size() == 0:
            break
    time.sleep(0.05)

for w in workers:
    w.stop()
time.sleep(0.1)
print("\nما بقي في الطابور:", q.size(), "| dead-letter:", [j["name"] for j in q.dead])
print("عدد المحاولات لكل مهمة:", attempts)
shutil.rmtree(work)
