from . import ast_nodes as A
from .errors import BondanRuntimeError, closest, type_name

class _Return(Exception):
    def __init__(self, value): self.value = value

class Env:
    def __init__(self, parent=None):
        self.vars = {}; self.parent = parent
    def define(self, name, value, mutable):
        self.vars[name] = (value, mutable)
    def get(self, name):
        if name in self.vars: return self.vars[name][0]
        if self.parent: return self.parent.get(name)
        raise KeyError(name)
    def set(self, name, value, line, col):
        if name in self.vars:
            _, mutable = self.vars[name]
            if not mutable:
                raise BondanRuntimeError(
                    f"متغیر '{name}' تغییرناپذیر است",
                    line=line, col=col, length=len(name),
                    hint=f"با let تعریف شده — برای تغییر از var استفاده کن")
            self.vars[name] = (value, True); return
        if self.parent: return self.parent.set(name, value, line, col)
        raise KeyError(name)
    def all_names(self):
        s = set(self.vars)
        if self.parent: s |= self.parent.all_names()
        return s

class Func:
    def __init__(self, decl, closure): self.decl, self.closure = decl, closure
    def __call__(self, args):
        d = self.decl
        if len(args) != len(d.params):
            raise BondanRuntimeError(
                f"تعداد آرگومان‌های '{d.name}' نادرست است",
                line=d.line, col=d.col,
                hint=f"{len(d.params)} انتظار می‌رفت، {len(args)} داده شد")
        env = Env(self.closure)
        for p, a in zip(d.params, args):
            env.define(p, a, False)
        try:
            for s in d.body: Interpreter.eval(s, env)
        except _Return as r:
            return r.value
        return None

BUILTINS = {
    "print": lambda *a: print(*a),
    "len":   lambda x: len(x),
    "str":   lambda x: str(x),
    "int":   lambda x: int(x),
    "float": lambda x: float(x),
    "type":  lambda x: type_name(x),
    "range": lambda n: list(range(n)),
}

class Interpreter:
    @staticmethod
    def eval(node, env):
        match node:
            case A.Number(v): return v
            case A.String(v): return v
            case A.InterpString(parts):
                out = []
                for p in parts:
                    if isinstance(p, str): out.append(p)
                    else: out.append(str(Interpreter.eval(p, env)))
                return "".join(out)
            case A.Bool(v): return v
            case A.Nil():   return None
            case A.Ident(name, line, col):
                try: return env.get(name)
                except KeyError:
                    if name in BUILTINS: return BUILTINS[name]
                    candidates = env.all_names() | set(BUILTINS)
                    sug = closest(name, candidates)
                    hint = f"آیا منظورتان '{sug}' بود؟" if sug else "قبل از استفاده با let یا var تعریفش کن"
                    raise BondanRuntimeError(
                        f"متغیر '{name}' تعریف نشده",
                        line=line, col=col, length=len(name), hint=hint)
            case A.Let(name, mut, val, _, _):
                env.define(name, Interpreter.eval(val, env), mut); return None
            case A.Assign(name, val, line, col):
                env.set(name, Interpreter.eval(val, env), line, col); return None
            case A.Fun():
                env.define(node.name, Func(node, env), False); return None
            case A.Lambda(p, body):
                fake = A.Fun("<lambda>", [p], [A.Return(body)], node.line, node.col)
                return Func(fake, env)
            case A.Binary(op, l, r, line, col):
                return Interpreter._binop(op, l, r, env, line, col)
            case A.Unary(op, e, line, col):
                v = Interpreter.eval(e, env)
                try: return -v if op == "-" else (not v)
                except TypeError:
                    raise BondanRuntimeError(
                        f"عملگر '{op}' برای {type_name(v)} تعریف نشده",
                        line=line, col=col)
            case A.Pipe(l, r, _, _):
                val = Interpreter.eval(l, env)
                if isinstance(r, A.Call):
                    fn = Interpreter.eval(r.callee, env)
                    args = [val] + [Interpreter.eval(a, env) for a in r.args]
                else:
                    fn = Interpreter.eval(r, env); args = [val]
                return Interpreter._call(fn, args, r.line, r.col)
            case A.Call(callee, args, line, col):
                fn = Interpreter.eval(callee, env)
                return Interpreter._call(fn, [Interpreter.eval(a, env) for a in args], line, col)
            case A.If(cond, then, els, _, _):
                branch = then if Interpreter.eval(cond, env) else els
                result = None
                for s in branch: result = Interpreter.eval(s, env)
                return result
            case A.While(cond, body, _, _):
                while Interpreter.eval(cond, env):
                    for s in body: Interpreter.eval(s, env)
                return None
            case A.For(var, iterable, body, line, col):
                items = Interpreter.eval(iterable, env)
                if not hasattr(items, "__iter__") or isinstance(items, str):
                    raise BondanRuntimeError(
                        f"مقدار از نوع {type_name(items)} قابل پیمایش نیست",
                        line=line, col=col,
                        hint="for فقط روی لیست کار می‌کند")
                for item in items:
                    local = Env(env); local.define(var, item, False)
                    for s in body: Interpreter.eval(s, local)
                return None
            case A.Return(value, _, _):
                raise _Return(None if value is None else Interpreter.eval(value, env))
            case A.Block(stmts):
                result = None
                for s in stmts: result = Interpreter.eval(s, env)
                return result
            case _:
                raise BondanRuntimeError(f"نود ناشناخته: {type(node).__name__}")

    @staticmethod
    def _call(fn, args, line, col):
        if isinstance(fn, Func): return fn(args)
        if callable(fn):         return fn(*args)
        raise BondanRuntimeError(
            f"این مقدار تابع نیست", line=line, col=col,
            hint=f"نوعش {type_name(fn)} است")

    @staticmethod
    def _binop(op, l, r, env, line, col):
        if op == "and":
            a = Interpreter.eval(l, env)
            return Interpreter.eval(r, env) if a else a
        if op == "or":
            a = Interpreter.eval(l, env)
            return a if a else Interpreter.eval(r, env)
        a = Interpreter.eval(l, env); b = Interpreter.eval(r, env)
        try:
            return {
                "+": lambda: a + b, "-": lambda: a - b, "*": lambda: a * b,
                "/": lambda: a / b, "%": lambda: a % b, "**": lambda: a ** b,
                "==": lambda: a == b, "!=": lambda: a != b,
                "<": lambda: a < b, "<=": lambda: a <= b,
                ">": lambda: a > b, ">=": lambda: a >= b,
            }[op]()
        except ZeroDivisionError:
            raise BondanRuntimeError("تقسیم بر صفر", line=line, col=col)
        except TypeError:
            hint = None
            if op == "+" and (isinstance(a, str) != isinstance(b, str)):
                hint = 'از "متن {x}" یا str(x) استفاده کن'
            raise BondanRuntimeError(
                f"عملگر '{op}' برای {type_name(a)} و {type_name(b)} تعریف نشده",
                line=line, col=col, hint=hint)