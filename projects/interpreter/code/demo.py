"""نشغّل البرنامج، ثم نعرض الـ AST لسطر صغير."""
import os

import mini

here = os.path.dirname(os.path.abspath(__file__))
source = open(os.path.join(here, "program.mini"), encoding="utf-8").read()

print("=== تشغيل program.mini ===")
mini.run_source(source)

print("\n=== AST لـ: let x = 1 + 2 * 3; ===")
tokens = mini.Lexer("let x = 1 + 2 * 3;").tokens
print(mini.Parser(tokens).program())

print("\n=== أخطاء واضحة ===")
for bad in ["let = 5;", "print(y);", "fn f(a) { return a; } print(f(1, 2));"]:
    try:
        mini.run_source(bad)
    except Exception as exc:
        print(f"{bad!r} -> {type(exc).__name__}: {exc}")
