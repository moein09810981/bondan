from .lexer import Lexer, T
from .ast_nodes import *
from .errors import BondanSyntaxError

PRECEDENCE = {
    T.PIPE: 1, T.OR: 2, T.AND: 3,
    T.EQ: 4, T.NE: 4, T.LT: 5, T.LE: 5, T.GT: 5, T.GE: 5,
    T.PLUS: 6, T.MINUS: 6, T.STAR: 7, T.SLASH: 7, T.PERCENT: 7,
    T.POWER: 8, T.LPAREN: 10,
}
RIGHT_ASSOC = {T.POWER}

class Parser:
    def __init__(self, tokens): self.ts, self.p = tokens, 0

    def peek(self, k=0): return self.ts[self.p + k]
    def advance(self): t = self.ts[self.p]; self.p += 1; return t

    def err(self, message, tok=None, hint=None):
        tok = tok or self.peek()
        length = max(1, len(str(tok.value))) if tok.value is not None else 1
        return BondanSyntaxError(message, line=tok.line, col=tok.col, length=length, hint=hint)

    def expect(self, ty, what=None, hint=None):
        t = self.advance()
        if t.type is not ty:
            name = what or ty.name
            raise self.err(f"انتظار {name} بود، {t.type.name} آمد", t, hint)
        return t

    def skip_nl(self):
        while self.peek().type is T.NEWLINE: self.advance()

    def parse_program(self):
        stmts = []; self.skip_nl()
        while self.peek().type is not T.EOF:
            stmts.append(self.parse_stmt()); self.skip_nl()
        return Block(stmts)

    def parse_stmt(self):
        t = self.peek()
        if t.type in (T.LET, T.VAR): return self.parse_let()
        if t.type is T.FUN:          return self.parse_fun()
        if t.type is T.IF:           return self.parse_if()
        if t.type is T.WHILE:        return self.parse_while()
        if t.type is T.FOR:          return self.parse_for()
        if t.type is T.RETURN:
            self.advance()
            if self.peek().type in (T.NEWLINE, T.RBRACE):
                return Return(None, t.line, t.col)
            return Return(self.parse_expr(), t.line, t.col)
        if t.type is T.IDENT and self.peek(1).type is T.ASSIGN:
            name = self.advance().value
            self.advance()
            return Assign(name, self.parse_expr(), t.line, t.col)
        return self.parse_expr()

    def parse_let(self):
        t = self.advance()
        name_tok = self.expect(T.IDENT, "نام متغیر", "مثلاً: let name = 5")
        self.expect(T.ASSIGN)
        return Let(name_tok.value, t.type is T.VAR, self.parse_expr(), t.line, t.col)

    def parse_block(self):
        self.expect(T.LBRACE, "'{'", "بلوک باید با '{' شروع شود")
        self.skip_nl()
        stmts = []
        while self.peek().type not in (T.RBRACE, T.EOF):
            stmts.append(self.parse_stmt()); self.skip_nl()
        self.expect(T.RBRACE, "'}'", "بلوک باز شده ولی بسته نشده")
        return stmts

    def parse_fun(self):
        t = self.advance()
        name_tok = self.expect(T.IDENT, "نام تابع", "مثلاً: fun greet(name) { }")
        self.expect(T.LPAREN)
        params = []
        while self.peek().type is not T.RPAREN:
            params.append(self.expect(T.IDENT, "نام پارامتر").value)
            if self.peek().type is T.COMMA: self.advance()
        self.expect(T.RPAREN)
        return Fun(name_tok.value, params, self.parse_block(), t.line, t.col)

    def parse_if(self):
        t = self.advance()
        cond = self.parse_expr()                  # بدون پرانتز
        then = self.parse_block()
        self.skip_nl()
        els = []
        if self.peek().type is T.ELSE:
            self.advance()
            self.skip_nl()
            if self.peek().type is T.IF: els = [self.parse_if()]
            else: els = self.parse_block()
        return If(cond, then, els, t.line, t.col)

    def parse_while(self):
        t = self.advance()
        cond = self.parse_expr()                  # بدون پرانتز
        return While(cond, self.parse_block(), t.line, t.col)

    def parse_for(self):
        t = self.advance()
        var = self.expect(T.IDENT, "نام متغیر حلقه").value
        self.expect(T.IN, "کلمه‌ی in", "مثلاً: for x in [1,2,3] { }")
        iterable = self.parse_expr()
        return For(var, iterable, self.parse_block(), t.line, t.col)

    def parse_expr(self, min_bp=0):
        left = self.nud(self.advance())
        while True:
            tok = self.peek()
            bp = PRECEDENCE.get(tok.type, 0)
            if bp <= min_bp: break
            self.advance()
            left = self.led(tok, left, bp)
        return left

    def nud(self, tok):
        if tok.type is T.NUMBER: return Number(tok.value, tok.line, tok.col)
        if tok.type is T.STRING: return self._parse_string(tok.value, tok.line, tok.col)
        if tok.type is T.TRUE:   return Bool(True, tok.line, tok.col)
        if tok.type is T.FALSE:  return Bool(False, tok.line, tok.col)
        if tok.type is T.NIL:    return Nil(tok.line, tok.col)
        if tok.type is T.IDENT:
            if self.peek().type is T.ARROW:
                self.advance()
                return Lambda(tok.value, self.parse_expr(1), tok.line, tok.col)
            return Ident(tok.value, tok.line, tok.col)
        if tok.type is T.MINUS:
            return Unary("-", self.parse_expr(7), tok.line, tok.col)
        if tok.type is T.NOT:
            return Unary("not", self.parse_expr(2), tok.line, tok.col)
        if tok.type is T.LPAREN:
            e = self.parse_expr(); self.expect(T.RPAREN); return e
        raise self.err(f"عبارت نامعتبر {tok.type.name}", tok,
                       "این‌جا انتظار یک مقدار یا متغیر بود")

    def led(self, tok, left, bp):
        OPS = {
            T.PLUS:"+", T.MINUS:"-", T.STAR:"*", T.SLASH:"/", T.PERCENT:"%",
            T.POWER:"**", T.EQ:"==", T.NE:"!=", T.LT:"<", T.LE:"<=",
            T.GT:">", T.GE:">=", T.AND:"and", T.OR:"or",
        }
        if tok.type in OPS:
            right = self.parse_expr(bp - 1 if tok.type in RIGHT_ASSOC else bp)
            return Binary(OPS[tok.type], left, right, tok.line, tok.col)
        if tok.type is T.PIPE:
            return Pipe(left, self.parse_expr(bp), tok.line, tok.col)
        if tok.type is T.LPAREN:
            args = []
            while self.peek().type is not T.RPAREN:
                args.append(self.parse_expr())
                if self.peek().type is T.COMMA: self.advance()
            self.expect(T.RPAREN)
            return Call(left, args, tok.line, tok.col)
        raise self.err(f"عملگر نامعتبر {tok.type.name}", tok)

    def _parse_string(self, text, line, col):
        if "{" not in text:
            return String(text, line, col)
        parts, buf, i = [], [], 0
        while i < len(text):
            ch = text[i]
            if ch == "{" and i+1 < len(text) and text[i+1] == "{":
                buf.append("{"); i += 2; continue
            if ch == "}" and i+1 < len(text) and text[i+1] == "}":
                buf.append("}"); i += 2; continue
            if ch == "{":
                if buf: parts.append("".join(buf)); buf = []
                depth, j = 1, i + 1
                while j < len(text) and depth > 0:
                    if text[j] == "{": depth += 1
                    elif text[j] == "}": depth -= 1
                    j += 1
                if depth != 0:
                    raise BondanSyntaxError("آکولاد در رشته بسته نشده",
                                            line=line, col=col+i, length=1,
                                            hint="یک '}' برای بستن فراموش شده")
                inner = text[i+1:j-1]
                sub = Parser(Lexer(inner).tokenize())
                sub.skip_nl()
                parts.append(sub.parse_expr())
                i = j
            else:
                buf.append(ch); i += 1
        if buf: parts.append("".join(buf))
        return InterpString(parts, line, col)

def parse(src):
    return Parser(Lexer(src).tokenize()).parse_program()