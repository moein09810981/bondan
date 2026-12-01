import sys
from .parser import parse
from .interpreter import Interpreter, Env
from .errors import BondanError, format_error

def main():
    args = sys.argv[1:]

    # بدون آرگومان یا با "repl" → REPL
    if not args or args[0] == "repl":
        from .repl import main as repl_main
        repl_main()
        return

    # bondan run <file>  یا  bondan <file>
    path = args[1] if args[0] == "run" and len(args) > 1 else args[0]

    try:
        source = open(path, encoding="utf-8").read()
    except FileNotFoundError:
        print(f"[error] فایل پیدا نشد: {path}", file=sys.stderr)
        sys.exit(1)

    try:
        Interpreter.eval(parse(source), Env())
    except BondanError as e:
        print(format_error(e, path, source), file=sys.stderr)
        sys.exit(1)
    except SyntaxError as e:
        print(f"[syntax error] {path}: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()