import sys
import os

try:
    import readline
    HISTFILE = os.path.expanduser("~/.bondan_history")
    try:
        readline.read_history_file(HISTFILE)
    except FileNotFoundError:
        pass
    import atexit
    atexit.register(lambda: readline.write_history_file(HISTFILE))
except ImportError:
    pass  # ویندوز بدون pyreadline — history نداریم ولی همه‌چیز کار می‌کنه

from .parser import parse
from .interpreter import Interpreter, Env
from .errors import BondanError, format_error

BANNER = """\
Bondan REPL  ·  v0.1
تایپ کن :help برای راهنما، :quit برای خروج
"""

HELP = """\
دستورات:
  :help       همین راهنما
  :vars       نمایش متغیرهای تعریف‌شده
  :reset      پاک کردن محیط
  :quit       خروج (یا Ctrl+D)

هر چیز دیگری اجرا می‌شود.
برای بلوک چندخطی:  fun f(x) {  ↵  return x*x  ↵  }
"""

PROMPT      = ">>> "
PROMPT_CONT = "... "

def _brace_balance(src):
    """تعداد آکولادهای باز نشده — با نادیده گرفتن رشته‌ها و کامنت‌ها."""
    depth, i, in_str = 0, 0, None
    while i < len(src):
        ch = src[i]
        if in_str:
            if ch == "\\":
                i += 2; continue
            if ch == in_str:
                in_str = None
        else:
            if ch == "#":
                j = src.find("\n", i)
                if j == -1: break
                i = j; continue
            if ch in "\"'":
                in_str = ch
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
        i += 1
    return depth

def _show(value):
    if isinstance(value, str):
        return repr(value)
    return str(value)

def main():
    print(BANNER)
    env = Env()

    while True:
        # ---------- خواندن ورودی ----------
        try:
            first = input(PROMPT)
        except (EOFError, KeyboardInterrupt):
            print(); return

        lines = [first]
        source = first
        while _brace_balance(source) > 0:
            try:
                nxt = input(PROMPT_CONT)
            except (EOFError, KeyboardInterrupt):
                print(); return
            lines.append(nxt)
            source = "\n".join(lines)

        # ---------- دستورات ----------
        s = source.strip()
        if s in (":quit", ":q", ":exit"):
            return
        if s in (":help", ":h", ":?"):
            print(HELP); continue
        if s in (":reset", ":r"):
            env = Env(); print("(محیط پاک شد)"); continue
        if s in (":vars", ":v"):
            if not env.vars:
                print("(هیچ متغیری تعریف نشده)")
            for name, (value, mutable) in sorted(env.vars.items()):
                kind = "var" if mutable else "let"
                print(f"  {kind} {name} = {_show(value)}")
            continue
        if not s:
            continue

        # ---------- اجرا ----------
        try:
            tree = parse(source)
            result = Interpreter.eval(tree, env)
            if result is not None:
                print(_show(result))
        except BondanError as e:
            print(format_error(e, "<repl>", source), file=sys.stderr)
        except SyntaxError as e:
            # خطاهای lexer
            print(f"[syntax error] {e}", file=sys.stderr)
        except Exception as e:
            print(f"[internal error] {type(e).__name__}: {e}", file=sys.stderr)

if __name__ == "__main__":
    main()