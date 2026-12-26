"""طابور مهام: workers، و retries بـbackoff، ومهام مؤجلة، و dead-letter."""
import json
import os
import threading
import time
import uuid

BASE = os.path.dirname(os.path.abspath(__file__))


class JobQueue:
    def __init__(self, path=os.path.join(BASE, "data", "queue.jsonl")):
        self.path = path
        self.lock = threading.Lock()
        self.ready = []            # (run_at, job)
        self.dead = []
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "a").close()

    def _persist(self, job):
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(job, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def enqueue(self, name, payload=None, delay=0.0, max_retries=2):
        job = {
            "id": uuid.uuid4().hex[:8],
            "name": name,
            "payload": payload or {},
            "attempts": 0,
            "max_retries": max_retries,
            "run_at": time.time() + delay,
        }
        with self.lock:
            self.ready.append((job["run_at"], job))
        self._persist(job)
        print(f"[queue] + {job['id']} {name} delay={delay:.1f}s")
        return job

    def _take(self):
        """نأخذ أقدم مهمة جاهزة، ونترك المؤجلة في الطابور."""
        now = time.time()
        with self.lock:
            self.ready.sort(key=lambda item: item[0])
            for i, (run_at, job) in enumerate(self.ready):
                if run_at <= now:
                    self.ready.pop(i)
                    return job
        return None

    def size(self):
        with self.lock:
            return len(self.ready)


class Worker(threading.Thread):
    def __init__(self, queue: JobQueue, handler, name):
        super().__init__(daemon=True)
        self.queue = queue
        self.handler = handler
        self.name = name
        self.stopping = False

    def run(self):
        while not self.stopping:
            job = self.queue._take()
            if job is None:
                time.sleep(0.05)
                continue
            job["attempts"] += 1
            t0 = time.time()
            try:
                result = self.handler(job)
                print(f"[{self.name}] ✓ {job['id']} {job['name']} attempt={job['attempts']} "
                      f"{(time.time() - t0) * 1000:.0f}ms -> {result}")
            except Exception as exc:
                if job["attempts"] <= job["max_retries"]:
                    backoff = 0.2 * (2 ** (job["attempts"] - 1))   # 0.2s, 0.4s, ...
                    job["run_at"] = time.time() + backoff
                    with self.queue.lock:
                        self.queue.ready.append((job["run_at"], job))
                    print(f"[{self.name}] ↻ {job['id']} failed ({exc}); retry #{job['attempts']} in {backoff:.1f}s")
                else:
                    # فشل نهائي: لا نرميها، بل نضعها في dead-letter
                    with self.queue.lock:
                        self.queue.dead.append(job)
                    print(f"[{self.name}] ✗ {job['id']} dead after {job['attempts']} attempts: {exc}")

    def stop(self):
        self.stopping = True
