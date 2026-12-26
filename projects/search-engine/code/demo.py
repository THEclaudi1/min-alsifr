"""نبني الـ index ونجرّب استعلامات حقيقية بالعربية والإنجليزية."""
import os

from engine import SearchEngine

engine = SearchEngine(os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs"))

queries = [
    "كيف يعمل websocket",
    "hash commit objects",
    "append only log crash",
    "الإجماع القائد majority",
    "بيتزا بالاناناس",
]

for q in queries:
    print(f'\n=== "{q}" ===')
    results = engine.search(q)
    if not results:
        print("لا توجد نتائج")
        continue
    for rank, (doc_id, score) in enumerate(results, 1):
        print(f"{rank}. {doc_id:<10} score={score:.4f}")
        print(f"   {engine.snippet(doc_id, q)}")

print('\n=== phrase: "Sec-WebSocket-Key" ===')
print(engine.phrase("Sec WebSocket Key"))
print('\n=== phrase: "قاعدة البيانات" ===')
print(engine.phrase("قاعدة البيانات"))
