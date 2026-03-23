import pytest
from main import apply, unify, infer, generalize, instantiate
from aast import Var, Lit, Lam, App, Let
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


class TestUnifyConst:
    def test_same(self):
        assert unify(TConst("Int"), TConst("Int")) == {}

    # different type, raise error
    def test_different(self):
        with pytest.raises(TypeError):
            unify(TConst("Int"), TConst("Bool"))


class TestUnifyVar:
    def test_var_with_const(self):
        assert unify(TVar("a"), TConst("Int")) == {"a": TConst("Int")}

    def test_const_with_var(self):
        # order shouldn't matter
        assert unify(TConst("Int"), TVar("a")) == {"a": TConst("Int")}

    def test_var_with_same_var(self):
        assert unify(TVar("a"), TVar("a")) == {}

    def test_var_with_different_var(self):
        assert unify(TVar("a"), TVar("b")) == {"a": TVar("b")}

    def test_occurs_check(self):
        # a cannot equal a -> Int (infinite type)
        with pytest.raises(TypeError):
            unify(TVar("a"), TFunc(TVar("a"), TConst("Int")))


class TestUnifyFunc:
    def test_simple(self):
        # (a -> b) ~ (Int -> Bool) => {a: Int, b: Bool}
        result = unify(
            TFunc(TVar("a"), TVar("b")),
            TFunc(TConst("Int"), TConst("Bool")),
        )
        assert result == {"a": TConst("Int"), "b": TConst("Bool")}

    def test_same_var_both_sides(self):
        # (a -> a) ~ (Int -> Int) => {a: Int}
        result = unify(
            TFunc(TVar("a"), TVar("a")),
            TFunc(TConst("Int"), TConst("Int")),
        )
        assert result == {"a": TConst("Int")}

    def test_constrains_via_arg(self):
        # (a -> a) ~ (Int -> b) => {a: Int, b: Int}
        # unifying args gives a=Int, then returns become Int ~ b
        result = unify(
            TFunc(TVar("a"), TVar("a")),
            TFunc(TConst("Int"), TVar("b")),
        )
        assert result == {"a": TConst("Int"), "b": TConst("Int")}

    def test_nested(self):
        # (a -> (b -> c)) ~ (Int -> (Bool -> Bool))
        result = unify(
            TFunc(TVar("a"), TFunc(TVar("b"), TVar("c"))),
            TFunc(TConst("Int"), TFunc(TConst("Bool"), TConst("Bool"))),
        )
        assert result == {
            "a": TConst("Int"),
            "b": TConst("Bool"),
            "c": TConst("Bool"),
        }

    def test_mismatch(self):
        # (Int -> a) ~ (Bool -> a) => error (Int != Bool)
        with pytest.raises(TypeError):
            unify(
                TFunc(TConst("Int"), TVar("a")),
                TFunc(TConst("Bool"), TVar("a")),
            )


def infer_ty(expr, env=None) -> TVar | TConst | TFunc:
    if env is None:
        env = {}
    s, ty = infer(env, {}, expr)
    return apply(s, ty)


class TestInferLit:
    def test_int(self):
        assert infer_ty(Lit(42, TConst("Int"))) == TConst("Int")

    def test_bool(self):
        assert infer_ty(Lit(True, TConst("Bool"))) == TConst("Bool")


class TestInferVar:
    def test_lookup(self):
        env = {"x": TConst("Int")}
        assert infer_ty(Var("x"), env) == TConst("Int")

    def test_unbound(self):
        with pytest.raises(TypeError):
            infer_ty(Var("x"))


class TestInferLam:
    def test_identity(self):
        # fun x -> x : a -> a
        _, ty = infer({}, {}, Lam("x", Var("x")))
        assert isinstance(ty, TFunc)
        assert ty.arg == ty.ret  # same type variable

    def test_const_body(self):
        # fun x -> 42 : a -> Int
        _, ty = infer({}, {}, Lam("x", Lit(42, TConst("Int"))))
        assert isinstance(ty, TFunc)
        assert ty.ret == TConst("Int")


class TestInferApp:
    def test_id_applied_to_int(self):
        # (fun x -> x) 42 : Int
        expr = App(Lam("x", Var("x")), Lit(42, TConst("Int")))
        assert infer_ty(expr) == TConst("Int")

    def test_id_applied_to_bool(self):
        # (fun x -> x) true : Bool
        expr = App(Lam("x", Var("x")), Lit(True, TConst("Bool")))
        assert infer_ty(expr) == TConst("Bool")

    def test_apply_wrong_type(self):
        # (fun f -> f 42) true — true is not a function, should fail
        expr = App(
            Lam("f", App(Var("f"), Lit(42, TConst("Int")))),
            Lit(True, TConst("Bool")),
        )
        with pytest.raises(TypeError):
            infer_ty(expr)


class TestInferLet:
    def test_simple(self):
        # let x = 42 in x : Int
        expr = Let("x", Lit(42, TConst("Int")), Var("x"))
        assert infer_ty(expr) == TConst("Int")

    def test_polymorphic(self):
        # let id = fun x -> x in id 42 : Int
        expr = Let("id", Lam("x", Var("x")), App(Var("id"), Lit(42, TConst("Int"))))
        assert infer_ty(expr) == TConst("Int")

    def test_let_polymorphism(self):
        # let id = fun x -> x in let a = id 42 in id true : Bool
        # id used as Int->Int then as Bool->Bool — only works with let-polymorphism
        expr = Let(
            "id",
            Lam("x", Var("x")),
            Let(
                "a",
                App(Var("id"), Lit(42, TConst("Int"))),
                App(Var("id"), Lit(True, TConst("Bool"))),
            ),
        )
        assert infer_ty(expr) == TConst("Bool")
