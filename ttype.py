from dataclasses import dataclass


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
    arg: object
    ret: object


@dataclass
class Forall:
    # list of variables that is being quantified
    vars: list
    ty: object
