from __future__ import annotations
from dataclasses import dataclass
from typing import Union

# any type that isnt quantified
Mono = Union["TVar", "TConst", "TFunc"]
# a type (mono or polymorphic)
Type = Union[Mono, "Forall"]


# unknown variables to be solved
@dataclass
class TVar:
    name: str


# concrete types like Bool
@dataclass
class TConst:
    name: str


# function type, argument type and return type
# e.g. a -> a, or Bool -> Bool
@dataclass
class TFunc:
    arg: Mono
    ret: Mono


@dataclass
class Forall:
    # list of variables that is being quantified
    vars: list[str]
    ty: Mono
