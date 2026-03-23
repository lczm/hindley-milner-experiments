from lark import Lark
from main import grammar

parser = Lark(grammar, parser="lalr")


# helper functions
def parses(src: str):
    tree = parser.parse(src)
    assert tree is not None
    return tree


class TestParseLetLiterals:
    def test_int(self):
        parses("let x = 42")

    def test_zero(self):
        parses("let x = 0")

    def test_true(self):
        parses("let x = true")

    def test_false(self):
        parses("let x = false")


class TestVariables:
    def test_var_xy(self):
        parses("let x = y")


class TestLambdas:
    def test_id(self):
        parses("let id = fun x -> x")

    def test_multiple_args(self):
        parses("let f = fun x y z -> z")

    def test_application(self):
        parses("let apply = fun f x -> f x")

    def test_nested_application(self):
        parses("let nested_apply = fun f x -> f (f x)")


class TestLet:
    def test_in(self):
        parses("let r = let x = 1 in x")
