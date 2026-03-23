import argparse
from typing import overload
from lark import Lark
from transformer import T
from aast import Var, Lit, Lam, App, Let
from ttype import Forall, Mono, TConst, TFunc, TVar, Type

VERBOSE = False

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
let result = twice id 42
"""


tree = parser.parse(try_infer)
# transform lark tree into a ast to process
ast = T().transform(tree)

def pretty_type(t: Type) -> str:
    if isinstance(t, TVar):
        return t.name
    elif isinstance(t, TConst):
        return t.name
    elif isinstance(t, TFunc):
        arg = pretty_type(t.arg)
        ret = pretty_type(t.ret)
        if isinstance(t.arg, TFunc):
            arg = f"({arg})"
        return f"{arg} -> {ret}"
    elif isinstance(t, Forall):
        vars = " ".join(t.vars)
        return f"∀{vars}. {pretty_type(t.ty)}"
    return str(t)


def pretty_expr(expr) -> str:
    if isinstance(expr, Lit):
        return str(expr.value)
    elif isinstance(expr, Var):
        return expr.name
    elif isinstance(expr, Lam):
        params = [expr.param]
        body = expr.body
        while isinstance(body, Lam):
            params.append(body.param)
            body = body.body
        return f"fun {' '.join(params)} -> {pretty_expr(body)}"
    elif isinstance(expr, App):
        func = pretty_expr(expr.func)
        arg = pretty_expr(expr.arg)
        if isinstance(expr.arg, (App, Lam)):
            arg = f"({arg})"
        return f"{func} {arg}"
    elif isinstance(expr, Let):
        return f"let {expr.name} = {pretty_expr(expr.defn)} in {pretty_expr(expr.body)}"
    return str(expr)


def pretty_subst(s: dict) -> str:
    if not s:
        return "{}"
    entries = [f"{k} := {pretty_type(v)}" for k, v in s.items()]
    return "{ " + ", ".join(entries) + " }"


def pretty_env(env: dict[str, Type]) -> str:
    if not env:
        return "{}"
    entries = [f"{k}: {pretty_type(v)}" for k, v in env.items()]
    return "{ " + ", ".join(entries) + " }"


_indent = 0


def log(msg: str):
    if VERBOSE:
        prefix = "  " * _indent
        print(f"{prefix}{msg}")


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


def occurs(name: str, t: Mono) -> bool:
    if isinstance(t, TVar):
        return t.name == name
    elif isinstance(t, TConst):
        return False
    elif isinstance(t, TFunc):
        return occurs(name, t.arg) or occurs(name, t.ret)
    return False


def unify(t1: Mono, t2: Mono) -> dict:
    if isinstance(t1, TConst) and isinstance(t2, TConst):
        if t1.name == t2.name:
            return {}
        raise TypeError(f"Cannot unify {t1} with {t2}")
    elif isinstance(t1, TVar):
        if t1 == t2:
            return {}
        if occurs(t1.name, t2):
            raise TypeError(f"Occurs check: {t1} appears in {t2}")
        return {t1.name: t2}
    elif isinstance(t2, TVar):
        if occurs(t2.name, t1):
            raise TypeError(f"Occurs check: {t2} appears in {t1}")
        return {t2.name: t1}
    elif isinstance(t1, TFunc) and isinstance(t2, TFunc):
        s1 = unify(t1.arg, t2.arg)
        s2 = unify(apply(s1, t1.ret), apply(s1, t2.ret))
        return compose_subst(s1, s2)
    else:
        raise TypeError(f"Cannot unify {t1} with {t2}")


def compose_subst(s1: dict, s2: dict) -> dict:
    # apply s2 to every value in s1, then merge with s2
    result = {k: apply(s2, v) for k, v in s1.items()}
    result.update(s2)
    return result


def free_vars(t: Type) -> set[str]:
    if isinstance(t, TVar):
        return {t.name}
    elif isinstance(t, TConst):
        return set()
    elif isinstance(t, TFunc):
        return free_vars(t.arg) | free_vars(t.ret)
    elif isinstance(t, Forall):
        return free_vars(t.ty) - set(t.vars)
    return set()


def free_vars_env(env: dict[str, Type]) -> set[str]:
    result: set[str] = set()
    for t in env.values():
        result |= free_vars(t)
    return result


# replace quantified variables with placeholder
def instantiate(scheme: Type) -> Mono:
    if isinstance(scheme, Forall):
        mapping = {v: get_unique_placeholder() for v in scheme.vars}
        return apply(mapping, scheme.ty)
    return scheme


def generalize(env: dict[str, Type], ty: Mono) -> Type:
    vars = list(free_vars(ty) - free_vars_env(env))
    if vars:
        return Forall(sorted(vars), ty)
    return ty


def infer(env: dict[str, Type], subst: dict, expr) -> tuple[dict, Mono]:
    global _indent

    if isinstance(expr, Lit):
        log(f"Lit: {expr.value} has type {pretty_type(expr.ty)}")
        return subst, expr.ty

    elif isinstance(expr, Var):
        if expr.name not in env:
            raise TypeError(f"Unbound variable: {expr.name}")
        scheme = env[expr.name]
        ty = instantiate(scheme)
        log(f"Var: {expr.name} looked up as {pretty_type(scheme)}")
        if isinstance(scheme, Forall):
            log(f"  instantiated to {pretty_type(ty)}")
        return subst, ty

    elif isinstance(expr, Lam):
        param_ty = get_unique_placeholder()
        log(f"Lam: fun {expr.param} -> ... , assign {expr.param} := {pretty_type(param_ty)}")
        new_env = {**env, expr.param: param_ty}
        _indent += 1
        s, body_ty = infer(new_env, subst, expr.body)
        _indent -= 1
        result_ty = TFunc(apply(s, param_ty), body_ty)
        log(f"Lam result: {pretty_type(result_ty)}")
        return s, result_ty

    elif isinstance(expr, App):
        log(f"App: {pretty_expr(expr)}")
        _indent += 1

        log(f"infer func: {pretty_expr(expr.func)}")
        s1, func_ty = infer(env, subst, expr.func)
        log(f"  func type = {pretty_type(func_ty)}")

        log(f"infer arg: {pretty_expr(expr.arg)}")
        s2, arg_ty = infer(env, s1, expr.arg)
        log(f"  arg type = {pretty_type(arg_ty)}")

        ret_ty = get_unique_placeholder()
        func_ty_resolved = apply(s2, func_ty)
        arg_ty_resolved = apply(s2, arg_ty)

        log(f"unify: {pretty_type(func_ty_resolved)} ~ {pretty_type(arg_ty_resolved)} -> {pretty_type(ret_ty)}")
        s3 = unify(func_ty_resolved, TFunc(arg_ty_resolved, ret_ty))
        log(f"  got subst: {pretty_subst(s3)}")

        s_final = compose_subst(s2, s3)
        result = apply(s_final, ret_ty)
        log(f"  return type = {pretty_type(result)}")
        _indent -= 1
        return s_final, result

    elif isinstance(expr, Let):
        log(f"Let: {expr.name} = {pretty_expr(expr.defn)}")
        _indent += 1
        s1, defn_ty = infer(env, subst, expr.defn)
        env_applied = {k: apply(s1, v) for k, v in env.items()}
        scheme = generalize(env_applied, defn_ty)
        log(f"  {expr.name} generalized to {pretty_type(scheme)}")
        new_env = {**env_applied, expr.name: scheme}
        log(f"infer body: {pretty_expr(expr.body)}")
        result = infer(new_env, s1, expr.body)
        _indent -= 1
        return result

    else:
        raise TypeError(f"Unknown expression: {expr}")


def infer_program(definitions):
    env: dict[str, Type] = {}
    subst: dict = {}
    for name, expr in definitions:
        if VERBOSE:
            print(f"\n{'='*50}")
            print(f"Inferring: let {name} = {pretty_expr(expr)}")
            print(f"{'='*50}")
        s, ty = infer(env, subst, expr)
        subst = s
        env_applied = {k: apply(subst, v) for k, v in env.items()}
        scheme = generalize(env_applied, ty)
        env[name] = scheme
        print(f"{name} : {pretty_type(scheme)}")
    return env


if __name__ == "__main__":
    argparser = argparse.ArgumentParser()
    argparser.add_argument("-v", "--verbose", action="store_true")
    args = argparser.parse_args()
    VERBOSE = args.verbose

    source = """
    let id = fun x -> x
    let const = fun x y -> x
    let compose = fun f g x -> f (g x)
    let flip = fun f x y -> f y x
    let twice = fun f x -> f (f x)
    let apply = fun f x -> f x
    let on = fun g f x y -> g (f x) (f y)
    let r1 = id 42
    let r2 = twice id 42
    let r3 = compose id id 42
    let poly = let id = fun x -> x in id id 42
    """

    tree = parser.parse(source)
    ast = T().transform(tree)
    infer_program(ast)
