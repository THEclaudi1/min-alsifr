"""نشغّل كودًا غير موثوق: limits على الـ CPU والذاكرة، و timeout، ومجلد معزول."""
import os
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
import time

MB = 1024 * 1024


def current_processes() -> int:
    """كم من process عند المستخدم نفسه الآن (RLIMIT_NPROC يُحسب على المستخدم)."""
    uid = os.getuid()
    count = 0
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            with open(f"/proc/{pid}/status") as f:
                for line in f:
                    if line.startswith("Uid:"):
                        if int(line.split()[1]) == uid:
                            count += 1
                        break
        except (FileNotFoundError, PermissionError):
            continue
    return count


def make_limits(cpu_seconds: int, memory_bytes: int, processes: int):
    def apply():
        os.setsid()                                   # مجموعة خاصة حتى نستطيع قتل كل شيء
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds + 1))
        resource.setrlimit(resource.RLIMIT_AS, (memory_bytes, memory_bytes))
        resource.setrlimit(resource.RLIMIT_FSIZE, (2 * MB, 2 * MB))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        resource.setrlimit(resource.RLIMIT_NPROC, (processes, processes))
    return apply


def run_untrusted(code: str, timeout=3.0, cpu_seconds=1, memory_mb=128, max_output=2000):
    workdir = tempfile.mkdtemp(prefix="sandbox-")
    script = os.path.join(workdir, "main.py")
    with open(script, "w", encoding="utf-8") as f:
        f.write(code)
    limit = make_limits(cpu_seconds, memory_mb * MB, current_processes() + 8)
    started = time.time()
    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-S", "main.py"],
            cwd=workdir,
            preexec_fn=limit,
            capture_output=True,
            timeout=timeout,
            env={"PATH": "/usr/bin:/bin", "HOME": workdir},   # بلا env الخاص بنا
        )
        duration = time.time() - started
        stdout = proc.stdout.decode("utf-8", "replace")[:max_output]
        stderr = proc.stderr.decode("utf-8", "replace")[-max_output:]
        if proc.returncode == 0:
            verdict = "نجح"
        elif proc.returncode < 0:
            verdict = f"قُتل بالإشارة {-proc.returncode} ({signal.Signals(-proc.returncode).name})"
        else:
            verdict = f"فشل (exit {proc.returncode})"
        return {"verdict": verdict, "exit": proc.returncode, "stdout": stdout,
                "stderr": stderr, "seconds": duration, "workdir": workdir}
    except subprocess.TimeoutExpired as exc:
        duration = time.time() - started
        return {"verdict": f"انتهى الوقت بعد {timeout}s", "exit": None,
                "stdout": (exc.stdout or b"").decode("utf-8", "replace")[:max_output],
                "stderr": "", "seconds": duration, "workdir": workdir}
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
