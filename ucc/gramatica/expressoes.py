# Expressões com síntese de tipos: cada ação devolve o tipo em p[0].
# Precedência, da menor para a maior: bool (||), join (&&), equality, rel,
# expr (+ -), term (* /), unary (! -), factor.

from ..codigo import emit
from ..erros import fail
from ..escopo import lookup
from ..tipos import Bool, Char, Float, Int, is_numeric, max_type


def incompat(line, a, b):
    fail(line, f"erro semântico: tipos {a} e {b} são incompatíveis")


def arith_check(line, a, b, instr):
    if not (is_numeric(a) and is_numeric(b)):
        incompat(line, a, b)
    emit(instr)
    return max_type(a, b)


def cmp_check(line, a, b, instr, symbol):
    if is_numeric(a) and is_numeric(b):
        if max_type(a, b) is Float:
            emit("CONV")
    elif not a.matches(b):
        incompat(line, a, b)
    emit(instr, comment=symbol)
    return Bool


def need_bool(line, t):
    if t is not Bool:
        fail(line, "erro semântico: a expressão não tem valor booleano")


def p_bool_or(p):
    '''bool : bool OR join'''
    if p[1] is not Bool or p[3] is not Bool:
        fail(p.lineno(2), "erro semântico: operandos de || devem ser booleanos")
    emit("DISJ")
    p[0] = Bool


def p_bool_join(p):
    '''bool : join'''
    p[0] = p[1]


def p_join_and(p):
    '''join : join AND equality'''
    if p[1] is not Bool or p[3] is not Bool:
        fail(p.lineno(2), "erro semântico: operandos de && devem ser booleanos")
    emit("CONJ")
    p[0] = Bool


def p_join_eq(p):
    '''join : equality'''
    p[0] = p[1]


def p_equality_eq(p):
    '''equality : equality EQ rel'''
    p[0] = cmp_check(p.lineno(2), p[1], p[3], "CMIG", "==")


def p_equality_ne(p):
    '''equality : equality NE rel'''
    p[0] = cmp_check(p.lineno(2), p[1], p[3], "CMDG", "!=")


def p_equality_rel(p):
    '''equality : rel'''
    p[0] = p[1]


def p_rel_lt(p):
    '''rel : expr LT expr'''
    p[0] = cmp_check(p.lineno(2), p[1], p[3], "CMME", "<")


def p_rel_le(p):
    '''rel : expr LE expr'''
    p[0] = cmp_check(p.lineno(2), p[1], p[3], "CMEG", "<=")


def p_rel_gt(p):
    '''rel : expr GT expr'''
    p[0] = cmp_check(p.lineno(2), p[1], p[3], "CMMA", ">")


def p_rel_ge(p):
    '''rel : expr GE expr'''
    p[0] = cmp_check(p.lineno(2), p[1], p[3], "CMAG", ">=")


def p_rel_expr(p):
    '''rel : expr'''
    p[0] = p[1]


def p_expr_plus(p):
    '''expr : expr PLUS term'''
    p[0] = arith_check(p.lineno(2), p[1], p[3], "SOMA")


def p_expr_minus(p):
    '''expr : expr MINUS term'''
    p[0] = arith_check(p.lineno(2), p[1], p[3], "SUBT")


def p_expr_term(p):
    '''expr : term'''
    p[0] = p[1]


def p_term_times(p):
    '''term : term TIMES unary'''
    p[0] = arith_check(p.lineno(2), p[1], p[3], "MULT")


def p_term_div(p):
    '''term : term DIVIDE unary'''
    p[0] = arith_check(p.lineno(2), p[1], p[3], "DIVI")


def p_term_unary(p):
    '''term : unary'''
    p[0] = p[1]


def p_unary_not(p):
    '''unary : NOT unary'''
    if p[2] is not Bool:
        fail(p.lineno(1), "erro semântico: operando de ! deve ser booleano")
    emit("NEGA")
    p[0] = Bool


def p_unary_minus(p):
    '''unary : MINUS unary'''
    if not is_numeric(p[2]):
        fail(p.lineno(1), "erro semântico: operando de - deve ser numérico")
    emit("INVR")
    p[0] = p[2]


def p_unary_factor(p):
    '''unary : factor'''
    p[0] = p[1]


def p_factor_paren(p):
    """factor : '(' bool ')'"""
    p[0] = p[2]


def p_factor_num(p):
    '''factor : NUM'''
    emit("CRCT", p[1])
    p[0] = Int


def p_factor_real(p):
    '''factor : REAL'''
    emit("CRCT", p[1])
    p[0] = Float


def p_factor_charlit(p):
    '''factor : CHARLIT'''
    emit("CRCT", p[1])
    p[0] = Char


def p_factor_true(p):
    '''factor : TRUE'''
    emit("CRCT", 1)
    p[0] = Bool


def p_factor_false(p):
    '''factor : FALSE'''
    emit("CRCT", 0)
    p[0] = Bool


def p_factor_id(p):
    '''factor : ID'''
    id_ = lookup(p.lineno(1), p[1])
    emit("CRVL", f"0,{id_.offset}", p[1])
    p[0] = id_.type
