from dataclasses import dataclass


@dataclass
class Var:
    name: str


@dataclass
class Lit:
    value: object
    ty: object  # TConst("Int") or TConst("Bool")


@dataclass
class Lam:
    param: str
    body: object


@dataclass
class App:
    func: object
    arg: object


@dataclass
class Let:
    name: str
    defn: object
    body: object
