from lark import Transformer
from aast import Var, Lit, Lam, App, Let
from ttype import TConst


class T(Transformer):
    def var(self, args):
        return Var(str(args[0]))

    # integers are typed int
    def lit_int(self, args):
        return Lit(int(args[0]), TConst("Int"))

    def lit_true(self, _):
        return Lit(True, TConst("Bool"))

    def lit_false(self, _):
        return Lit(False, TConst("Bool"))

    def lam(self, args):
        # args = [param1, param2, ..., body]
        # "fun x y -> e" desugars to Lam("x", Lam("y", e))
        # given multi args, curry them
        *params, body = args
        for p in reversed(params):
            body = Lam(str(p), body)
        return body

    def app(self, args):
        if len(args) == 1:
            return args[0]  # pass-through: app -> atom
        return App(args[0], args[1])

    def let(self, args):
        name, defn, body = args
        return Let(str(name), defn, body)

    def atom(self, args):
        return args[0]

    def expr(self, args):
        return args[0]

    def definition(self, args):
        name, expr = args
        return (str(name), expr)

    def start(self, args):
        return args
