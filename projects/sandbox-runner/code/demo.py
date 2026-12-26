"""أربعة سيناريوهات: كود سليم، و boucle لا نهائية، وذاكرة كبيرة، و fork bomb."""
from sandbox import run_untrusted

cases = {
    "كود سليم": """
total = sum(i * i for i in range(10))
print("sum of squares:", total)
""",
    "boucle لا نهائية": """
print("بدأت...")
while True:
    pass
""",
    "ذاكرة كبيرة": """
print("أملأ الذاكرة...")
big = []
while True:
    big.append("x" * 1024 * 1024)
""",
    "fork bomb": """
import os
import sys
print("أحاول توليد عمليات...", flush=True)
count = 0
while True:
    try:
        os.fork()
        count += 1
    except OSError as exc:
        print("توقف عند", count, "عملية:", exc, flush=True)
        sys.exit(3)
""",
}

for name, code in cases.items():
    print(f"\n=== {name} ===")
    result = run_untrusted(code, timeout=2.0, cpu_seconds=1, memory_mb=64)
    print("الحكم:", result["verdict"], f"| الوقت: {result['seconds']:.2f}s")
    if result["stdout"].strip():
        print("stdout:", result["stdout"].strip()[:300])
    if result["stderr"].strip():
        last = [line for line in result["stderr"].strip().splitlines() if line.strip()][-1]
        print("stderr (آخر سطر):", last[:200])
