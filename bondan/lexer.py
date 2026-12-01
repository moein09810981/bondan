from dataclasses import dataclass
from enum import Enum, auto

class T(Enum):
    NUMBER=auto(); STRING=auto(); IDENT=auto()
    LET=auto(); VAR=auto(); FUN=auto(); IF=auto(); ELSE=auto()
    WHILE=auto(); FOR=auto(); IN=auto(); RETURN=auto()
    TRUE=auto(); FALSE=auto(); NIL=auto()
    AND=auto(); OR=auto(); NOT=auto()
    PLUS=auto(); MINUS=auto(); STAR=auto(); SLASH=auto(); PERCENT=auto(); POWER=auto()
    EQ=auto(); NE=auto(); LT=auto(); LE=auto(); GT=auto(); GE=auto()
    ASSIGN=auto(); ARROW=auto(); PIPE=auto()
    LPAREN=auto(); RPAREN=auto(); LBRACE=auto(); RBRACE=auto()
    COMMA=auto(); NEWLINE=auto(); EOF=auto()

KEYWORDS = {
    "let": T.LET, "var": T.VAR, "fun": T.FUN, "if": T.IF, "else": T.ELSE,
    "while": T.WHILE, "for": T.FOR, "in": T.IN, "return": T.RETURN,
    "true": T.TRUE, "false": T.FALSE, "nil": T.NIL,
    "and": T.AND, "or": T.OR, "not": T.NOT,
}

OPS = [
    ("==", T.EQ), ("!=", T.NE), ("<=", T.LE), (">=", T.GE), ("**", T.POWER),
    ("->", T.ARROW), ("|>", T.PIPE),
    ("+", T.PLUS), ("-", T.MINUS), ("*", T.STAR), ("/", T.SLASH), ("%", T.PERCENT),
    ("=", T.ASSIGN), ("<", T.LT), (">", T.GT),
    ("(", T.LPAREN), (")", T.RPAREN),
    ("{", T.LBRACE), ("}", T.RBRACE), (",", T.COMMA),
]

@dataclass
class Token:
    type: T
    value: object
    line: int
    col: int

class Lexer:
    def __init__(self, src):
        self.src, self.i, self.line, self.col = src, 0, 1, 0
        self.tokens = []

    def peek(self, k=0):
        j = self.i + k
        return self.src[j] if j < len(self.src) else "\0"

    def advance(self):
        ch = self.src[self.i]; self.i += 1
        if ch == "\n":
            self.line += 1; self.col = 0
        else:
            self.col += 1
        return ch

    def tokenize(self):
        while self.i < len(self.src):
            ch = self.peek()
            if ch == "\n":
                self.advance()
                self.tokens.append(Token(T.NEWLINE, None, self.line, self.col))
            elif ch in " \t\r":
                self.advance()
            elif ch == "#":
                while self.peek() not in "\n\0": self.advance()
            elif ch.isdigit():
                self._number()
            elif ch in "\"'":
                self._string(ch)
            elif ch.isalpha() or ch == "_":
                self._ident()
            else:
                self._op()
        self.tokens.append(Token(T.NEWLINE, None, self.line, self.col))
        self.tokens.append(Token(T.EOF, None, self.line, self.col))
        return self.tokens

    def _number(self):
        s, c = self.i, self.col
        while self.peek().isdigit(): self.advance()
        is_float = False
        if self.peek() == "." and self.peek(1).isdigit():
            is_float = True; self.advance()
            while self.peek().isdigit(): self.advance()
        txt = self.src[s:self.i]
        self.tokens.append(Token(T.NUMBER,
            float(txt) if is_float else int(txt), self.line, c))

    def _string(self, q):
        line, col = self.line, self.col
        self.advance(); out = []
        while self.peek() not in (q + "\0"):
            ch = self.advance()
            if ch == "\\":
                out.append({"n":"\n","t":"\t","\\":"\\",'"':'"',"'":"'"}.get(self.advance(), ""))
            else:
                out.append(ch)
        if self.peek() != q:
            raise SyntaxError(f"رشته بسته نشد (خط {line})")
        self.advance()
        self.tokens.append(Token(T.STRING, "".join(out), line, col))

    def _ident(self):
        s, c = self.i, self.col
        while self.peek().isalnum() or self.peek() == "_": self.advance()
        txt = self.src[s:self.i]
        self.tokens.append(Token(KEYWORDS.get(txt, T.IDENT), txt, self.line, c))

    def _op(self):
        c = self.col
        for text, ty in OPS:
            if self.src.startswith(text, self.i):
                for _ in text: self.advance()
                self.tokens.append(Token(ty, text, self.line, c))
                return
        raise SyntaxError(f"کاراکتر ناشناس {self.peek()!r} (خط {self.line})")