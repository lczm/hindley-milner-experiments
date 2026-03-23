from lark import Lark
from transformer import T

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
