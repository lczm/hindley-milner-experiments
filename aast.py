from __future__ import annotations
from dataclasses import dataclass
from typing import TYPE_CHECKING, Union

if TYPE_CHECKING:
    from ttype import Mono

# a union of all expression types
Expr = Union["Var", "Lit", "Lam", "App", "Let"]


@dataclass
class Var:
    name: str


@dataclass
class Lit:
    value: object
    ty: Mono


@dataclass
class Lam:
    param: str
    body: Expr


@dataclass
class App:
    func: Expr
    arg: Expr


@dataclass
class Let:
    name: str
    defn: Expr
    body: Expr
