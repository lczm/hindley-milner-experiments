from main import apply
from ttype import TVar, TConst, TFunc, Forall

M = {
    "a": TConst("Int"),  # a -> Int
    "b": TConst("Bool"),  # b -> Bool
}


class TestApplyTVar:
    def test_substitutes_known_var(self):
        assert apply(M, TVar("a")) == TConst("Int")

    def test_unknown(self):
        assert apply(M, TVar("c")) == TVar("c")

    def test_unknown2(self):
        assert apply({}, TVar("a")) == TVar("a")


# constants should just not change in general
class TestApplyTConst:
    def test_const_unchanged(self):
        assert apply(M, TConst("Int")) == TConst("Int")

    def test_const_unchanged2(self):
        assert apply(M, TConst("Bool")) == TConst("Bool")


class TestApplyTFunc:
    def test_substitutes_in_arg(self):
        # (a -> Bool) => (Int -> Bool)
        assert apply(M, TFunc(TVar("a"), TConst("Bool"))) == TFunc(
            TConst("Int"), TConst("Bool")
        )

    def test_substitutes_in_ret(self):
        # (Int -> b) => (Int -> Bool)
        assert apply(M, TFunc(TConst("Int"), TVar("b"))) == TFunc(
            TConst("Int"), TConst("Bool")
        )

    def test_substitutes_both(self):
        # (a -> b) => (Int -> Bool)
        assert apply(M, TFunc(TVar("a"), TVar("b"))) == TFunc(
            TConst("Int"), TConst("Bool")
        )

    def test_nested_func(self):
        # (a -> (a -> a)) => (Int -> (Int -> Int))
        assert apply(M, TFunc(TVar("a"), TFunc(TVar("a"), TVar("a")))) == TFunc(
            TConst("Int"), TFunc(TConst("Int"), TConst("Int"))
        )


class TestApplyForall:
    def test_skips_quantified_var(self):
        # forall a. a -> a  is unchanged (a is bound)
        ty = Forall(["a"], TFunc(TVar("a"), TVar("a")))
        assert apply(M, ty) == ty

    def test_substitutes_free_var(self):
        # forall a. a -> b  =>  forall a. a -> Bool  (b is free)
        assert apply(M, Forall(["a"], TFunc(TVar("a"), TVar("b")))) == Forall(
            ["a"], TFunc(TVar("a"), TConst("Bool"))
        )
