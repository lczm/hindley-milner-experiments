from typing import overload

from lark import Lark
from transformer import T
from ttype import Forall, Mono, TConst, TFunc, TVar, Type

grammar = """
    start: definition+
    definition: "let" NAME "=" expr

    expr: "fun" NAME+ "->" expr   -> lam
        | "let" NAME "=" expr "in" expr -> let
        | app

    app: app atom                 -> app
       | atom

    atom: NAME                    -> var
        | INT                     -> lit_int
        | "true"                  -> lit_true
        | "false"                 -> lit_false
        | "(" expr ")"

    %import common.CNAME -> NAME
    %import common.INT
    %import common.WS
    %ignore WS
    %ignore /--[^\\n]*/
"""

parser = Lark(grammar, parser="lalr")

try_infer = """
let compose = fun f g x -> f (g x)
let id = fun x -> x
let twice = fun f x -> f (f x)
let result = compose twice id 42
"""


tree = parser.parse(try_infer)
# transform lark tree into a ast to process
ast = T().transform(tree)
# debug prints
for name, expr in ast:
    print(f"{name} = {expr}")

counter = 0


# to generate unknown type names
def get_unique_placeholder():
    global counter
    counter += 1
    return TVar(f"t{counter}")


@overload
def apply(mapping: dict, ttype: Mono) -> Mono: ...
@overload
def apply(mapping: dict, ttype: Type) -> Type: ...
def apply(mapping: dict, ttype: Type):
    if isinstance(ttype, TVar):
        if ttype.name in mapping:
            return mapping[ttype.name]
        return ttype
    elif isinstance(ttype, TConst):
        # pass through, constants dont change
        return ttype
    elif isinstance(ttype, TFunc):
        return TFunc(apply(mapping, ttype.arg), apply(mapping, ttype.ret))
    elif isinstance(ttype, Forall):
        exclude_quantified_mapping = {
            k: v for k, v in mapping.items() if k not in ttype.vars
        }
        return Forall(ttype.vars, apply(exclude_quantified_mapping, ttype.ty))
