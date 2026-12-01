def _levenshtein(a, b):
    if len(a) < len(b): a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j-1] + 1, prev[j-1] + (ca != cb)))
        prev = cur
    return prev[-1]

def closest(word, candidates, max_dist=3):
    if not candidates: return None
    best, best_d = None, max_dist + 1
    for c in candidates:
        d = _levenshtein(word, c)
        if d < best_d: best, best_d = c, d
    return best if best_d <= max_dist else None

PERSIAN_TYPES = {
    "int": "عدد", "float": "عدد اعشاری", "str": "رشته",
    "bool": "بولین", "NoneType": "nil", "list": "لیست", "dict": "دیکشنری",
}
def type_name(v):
    return PERSIAN_TYPES.get(type(v).__name__, type(v).__name__)

class BondanError(Exception):
    def __init__(self, message, line=None, col=0, length=1, hint=None):
        self.message = message; self.line = line
        self.col = col; self.length = length; self.hint = hint
        super().__init__(message)

class BondanSyntaxError(BondanError): pass
class BondanRuntimeError(BondanError): pass

def format_error(err, filename, source):
    if err.line is None:
        return f"{filename}: {err.message}"
    lines = source.splitlines()
    if not (1 <= err.line <= len(lines)):
        return f"{filename}:{err.line}: {err.message}"
    src = lines[err.line - 1]
    ln = str(err.line); pad = " " * len(ln)
    marker = " " * max(0, err.col) + "^" * max(1, err.length)
    parts = [
        f"{filename}:{err.line}:{err.col + 1}",
        f"{pad}  │",
        f"{ln}  │ {src}",
        f"{pad}  │ {marker}",
        f"{pad}  │",
        f"{pad}  ╰─▶ {err.message}",
    ]
    if err.hint:
        parts.append(f"{pad}      💡 {err.hint}")
    return "\n".join(parts)