from lark import Lark

grammar = """
    start: def+
    def: "let" NAME "=" expr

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

tree = parser.parse("""
    let id = fun x -> x
    let r = id 42
""")
print(tree.pretty())
