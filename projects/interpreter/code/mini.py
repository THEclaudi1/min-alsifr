"""لغة برمجة صغيرة: lexer ← parser ← AST ← evaluator، كل شيء بأيدينا."""
import re
import sys

KEYWORDS = {"let", "fn", "if", "else", "while", "return", "print", "true", "false", "nil"}
TOKEN_RE = re.compile(
    r"""
      \s+                      # مسافات
    | \#[^\n]*                 # تعليق
    | (?P<num>\d+(?:\.\d+)?)
    | (?P<str>"(?:[^"\\]|\\.)*")
    | (?P<ident>[A-Za-z_\u0600-\u06FF][A-Za-z0-9_\u0600-\u06FF]*)
    | (?P<op>==|!=|<=|>=|[-+*/%<>=(){},;!])
    """,
    re.VERBOSE,
)


class Lexer:
    def __init__(self, source: str):
        self.tokens = []
        pos = 0
        while pos < len(source):
            match = TOKEN_RE.match(source, pos)
            if not match:
                raise SyntaxError(f"حرف غير مفهوم: {source[pos]!r}")
            pos = match.end()
            kind = match.lastgroup
            text = match.group()
            if kind is None:
                continue                      # مسافة أو تعليق
            if kind == "ident" and text in KEYWORDS:
                kind = "kw"
            self.tokens.append((kind, text))
        self.tokens.append(("eof", ""))
        print(f"[lexer] {len(self.tokens) - 1} token")


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.i = 0

    def peek(self, offset=0):
        return self.tokens[self.i + offset]

    def check(self, kind, value=None):
        tok_kind, tok_value = self.peek()
        return tok_kind == kind and (value is None or tok_value == value)

    def take(self, kind=None, value=None):
        tok_kind, tok_value = self.peek()
        if kind and tok_kind != kind:
            raise SyntaxError(f"كنت أتوقع {kind} ووجدت {tok_value!r}")
        if value and tok_value != value:
            raise SyntaxError(f"كنت أتوقع {value!r} ووجدت {tok_value!r}")
        self.i += 1
        return tok_value

    # ---------- statements ----------
    def program(self):
        statements = []
        while not self.check("eof"):
            statements.append(self.statement())
        return ("block", statements)

    def block(self):
        self.take("op", "{")
        statements = []
        while not self.check("op", "}"):
            statements.append(self.statement())
        self.take("op", "}")
        return ("block", statements)

    def statement(self):
        if self.check("kw", "let"):
            self.take()
            name = self.take("ident")
            self.take("op", "=")
            value = self.expression()
            self.take("op", ";")
            return ("let", name, value)
        if self.check("kw", "fn"):
            self.take()
            name = self.take("ident")
            self.take("op", "(")
            params = []
            while not self.check("op", ")"):
                params.append(self.take("ident"))
                if self.check("op", ","):
                    self.take()
            self.take("op", ")")
            return ("fn", name, params, self.block())
        if self.check("kw", "if"):
            self.take()
            self.take("op", "(")
            cond = self.expression()
            self.take("op", ")")
            then = self.block()
            other = None
            if self.check("kw", "else"):
                self.take()
                other = self.block()
            return ("if", cond, then, other)
        if self.check("kw", "while"):
            self.take()
            self.take("op", "(")
            cond = self.expression()
            self.take("op", ")")
            return ("while", cond, self.block())
        if self.check("kw", "return"):
            self.take()
            value = None if self.check("op", ";") else self.expression()
            self.take("op", ";")
            return ("return", value)
        if self.check("kw", "print"):
            self.take()
            values = []
            if self.check("op", "("):        # print(...) أو print ... ;
                self.take()
                while not self.check("op", ")"):
                    values.append(self.expression())
                    if self.check("op", ","):
                        self.take()
                self.take("op", ")")
            else:
                values.append(self.expression())
                while self.check("op", ","):
                    self.take()
                    values.append(self.expression())
            self.take("op", ";")
            return ("print", values)
        if self.check("op", "{"):
            return self.block()
        if self.check("ident") and self.peek(1) == ("op", "="):
            name = self.take("ident")
            self.take("op", "=")
            value = self.expression()
            self.take("op", ";")
            return ("assign", name, value)
        expr = self.expression()
        self.take("op", ";")
        return ("expr", expr)

    # ---------- expressions ----------
    def expression(self):
        return self.comparison()

    def comparison(self):
        node = self.additive()
        while self.peek()[1] in ("==", "!=", "<", "<=", ">", ">="):
            op = self.take("op")
            node = ("binop", op, node, self.additive())
        return node

    def additive(self):
        node = self.multiplicative()
        while self.peek()[1] in ("+", "-"):
            op = self.take("op")
            node = ("binop", op, node, self.multiplicative())
        return node

    def multiplicative(self):
        node = self.unary()
        while self.peek()[1] in ("*", "/", "%"):
            op = self.take("op")
            node = ("binop", op, node, self.unary())
        return node

    def unary(self):
        if self.peek()[1] in ("-", "!"):
            op = self.take("op")
            return ("unop", op, self.unary())
        return self.call()

    def call(self):
        node = self.primary()
        while self.check("op", "("):
            self.take()
            args = []
            while not self.check("op", ")"):
                args.append(self.expression())
                if self.check("op", ","):
                    self.take()
            self.take("op", ")")
            node = ("call", node, args)
        return node

    def primary(self):
        kind, value = self.peek()
        if kind == "num":
            self.take()
            return ("lit", float(value) if "." in value else int(value))
        if kind == "str":
            self.take()
            return ("lit", value[1:-1].replace('\\"', '"').replace("\\n", "\n"))
        if kind == "ident":
            self.take()
            return ("var", value)
        if kind == "kw" and value in ("true", "false", "nil"):
            self.take()
            return ("lit", {"true": True, "false": False, "nil": None}[value])
        if self.check("op", "("):
            self.take()
            node = self.expression()
            self.take("op", ")")
            return node
        raise SyntaxError(f"لم أفهم {value!r}")


# ---------- evaluation ----------

class Env:
    def __init__(self, parent=None):
        self.vars = {}
        self.parent = parent

    def define(self, name, value):
        self.vars[name] = value

    def get(self, name):
        env = self
        while env:
            if name in env.vars:
                return env.vars[name]
            env = env.parent
        raise NameError(f"المتغير {name!r} غير موجود")

    def assign(self, name, value):
        env = self
        while env:
            if name in env.vars:
                env.vars[name] = value
                return
            env = env.parent
        raise NameError(f"لا يمكن إعطاء قيمة لـ{name!r}، فهو غير معرّف")


class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class Function:
    def __init__(self, name, params, body, closure):
        self.name = name
        self.params = params
        self.body = body
        self.closure = closure

    def __repr__(self):
        return f"<fn {self.name}({', '.join(self.params)})>"


def to_text(value):
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if value is None:
        return "nil"
    if value is True:
        return "true"
    if value is False:
        return "false"
    return str(value)


def evaluate(node, env):
    kind = node[0]
    if kind == "lit":
        return node[1]
    if kind == "var":
        return env.get(node[1])
    if kind == "binop":
        op, left, right = node[1], evaluate(node[2], env), evaluate(node[3], env)
        if op == "+":
            return left + right
        if op == "-":
            return left - right
        if op == "*":
            return left * right
        if op == "/":
            return left / right
        if op == "%":
            return left % right
        if op == "==":
            return left == right
        if op == "!=":
            return left != right
        if op == "<":
            return left < right
        if op == "<=":
            return left <= right
        if op == ">":
            return left > right
        if op == ">=":
            return left >= right
    if kind == "unop":
        value = evaluate(node[2], env)
        return -value if node[1] == "-" else not value
    if kind == "call":
        fn = evaluate(node[1], env)
        args = [evaluate(arg, env) for arg in node[2]]
        if not isinstance(fn, Function):
            raise TypeError(f"{fn!r} ليس دالة")
        if len(args) != len(fn.params):
            raise TypeError(f"{fn.name} تأخذ {len(fn.params)} arguments وأعطيت {len(args)}")
        local = Env(fn.closure)
        for name, value in zip(fn.params, args):
            local.define(name, value)
        try:
            run(fn.body, local)
        except ReturnSignal as signal:
            return signal.value
        return None
    raise RuntimeError(f"node غير معروف: {kind}")


def run(node, env):
    kind = node[0]
    if kind == "block":
        for statement in node[1]:
            run(statement, env)
        return
    if kind == "let":
        env.define(node[1], evaluate(node[2], env))
        return
    if kind == "assign":
        env.assign(node[1], evaluate(node[2], env))
        return
    if kind == "fn":
        env.define(node[1], Function(node[1], node[2], node[3], env))
        return
    if kind == "if":
        if evaluate(node[1], env):
            run(node[2], env)
        elif node[3] is not None:
            run(node[3], env)
        return
    if kind == "while":
        guard = 0
        while evaluate(node[1], env):
            run(node[2], env)
            guard += 1
            if guard > 1_000_000:
                raise RuntimeError("boucle بلا نهاية")
        return
    if kind == "return":
        raise ReturnSignal(evaluate(node[1], env) if node[1] else None)
    if kind == "print":
        print(" ".join(to_text(evaluate(value, env)) for value in node[1]))
        return
    if kind == "expr":
        evaluate(node[1], env)
        return
    raise RuntimeError(f"statement غير معروف: {kind}")


def run_source(source: str, env=None):
    tokens = Lexer(source).tokens
    tree = Parser(tokens).program()
    env = env or Env()
    run(tree, env)
    return env


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f:
            run_source(f.read())
    else:
        print("usage: python3 mini.py program.mini")
