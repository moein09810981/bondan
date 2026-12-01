import sys
from .parser import parse
from .interpreter import Interpreter, Env
from .errors import BondanError, format_error

def main():
    if len(sys.argv) < 2:
        print("usage: python -m bondan <file.bdn>"); sys.exit(1)
    path = sys.argv[1]
    source = open(path, encoding="utf-8").read()
    try:
        Interpreter.eval(parse(source), Env())
    except BondanError as e:
        print(format_error(e, path, source), file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()