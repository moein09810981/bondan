from dataclasses import dataclass, field

@dataclass
class Node: pass

@dataclass
class Number(Node):
    value: object
    line: int = 0; col: int = 0

@dataclass
class String(Node):
    value: str
    line: int = 0; col: int = 0

@dataclass
class InterpString(Node):        # "Salam {name}!"
    parts: list                  # list[str | Node]
    line: int = 0; col: int = 0

@dataclass
class Bool(Node):
    value: bool
    line: int = 0; col: int = 0

@dataclass
class Nil(Node):
    line: int = 0; col: int = 0

@dataclass
class Ident(Node):
    name: str
    line: int = 0; col: int = 0

@dataclass
class Unary(Node):
    op: str; operand: Node
    line: int = 0; col: int = 0

@dataclass
class Binary(Node):
    op: str; left: Node; right: Node
    line: int = 0; col: int = 0

@dataclass
class Pipe(Node):
    left: Node; right: Node
    line: int = 0; col: int = 0

@dataclass
class Call(Node):
    callee: Node; args: list
    line: int = 0; col: int = 0

@dataclass
class Lambda(Node):
    param: str; body: Node
    line: int = 0; col: int = 0

@dataclass
class Let(Node):
    name: str; mutable: bool; value: Node
    line: int = 0; col: int = 0

@dataclass
class Assign(Node):
    name: str; value: Node
    line: int = 0; col: int = 0

@dataclass
class Fun(Node):
    name: str; params: list; body: list
    line: int = 0; col: int = 0

@dataclass
class If(Node):
    cond: Node; then: list; els: list
    line: int = 0; col: int = 0

@dataclass
class While(Node):
    cond: Node; body: list
    line: int = 0; col: int = 0

@dataclass
class For(Node):
    var: str; iterable: Node; body: list
    line: int = 0; col: int = 0

@dataclass
class Return(Node):
    value: object
    line: int = 0; col: int = 0

@dataclass
class Block(Node):
    stmts: list = field(default_factory=list)
    line: int = 0; col: int = 0