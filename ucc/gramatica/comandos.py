# Atribuição, print e read. loc 'direct' grava com ARMZ; 'indirect' (a[i],
# r.c, #p) já deixou o endereço na pilha e grava com ARMI pelo temporário.

from ..codigo import emit
from ..erros import fail
from ..escopo import lookup, need_pointer, temp_addr
from ..tipos import Array, Bool, is_numeric
from .expressoes import incompat


def check_assign(line, target, value):
    if not ((is_numeric(target) and is_numeric(value)) or target.matches(value)):
        incompat(line, target, value)


def store(loc):
    if loc['kind'] == 'direct':
        emit("ARMZ", f"0,{loc['id'].offset}", loc['name'])
    else:
        emit("ARMI", temp_addr(), f"{loc['name']} via temp")


def p_loc(p):
    '''loc : ID'''
    id_ = lookup(p.lineno(1), p[1])
    p[0] = {'kind': 'direct', 'id': id_, 'name': p[1], 'type': id_.type}


def p_loc_deref(p):
    """loc : '#' ID"""
    id_ = need_pointer(p.lineno(2), p[2])
    emit("CRVL", f"0,{id_.offset}", p[2])
    p[0] = {'kind': 'indirect', 'name': f"#{p[2]}", 'type': id_.type.of}


def p_loc_indirect(p):
    '''loc : arr_ref
           | field_ref'''
    if isinstance(p[1]['type'], Array):
        fail(p.lineno(1), f"erro semântico: acesso incompleto ao arranjo '{p[1]['name']}'")
    p[0] = dict(p[1], kind='indirect')


def p_assign_head(p):
    '''assign_head : loc ASSIGN'''
    # o endereço sai da pilha antes de avaliar o lado direito
    if p[1]['kind'] == 'indirect':
        emit("ARMZ", temp_addr(), "temp <- endereço")
    p[0] = p[1]


def p_assign_expr(p):
    '''assign_expr : assign_head bool'''
    check_assign(p.lineno(1), p[1]['type'], p[2])
    store(p[1])


def p_stmt_assign(p):
    """stmt : assign_expr ';'"""


def p_stmt_print(p):
    """stmt : PRINT '(' bool ')' ';'"""
    if p[3] is Bool:
        fail(p.lineno(1), "erro semântico: a expressão de print deveria ter valor numérico")
    emit("IMPR")


def p_stmt_read(p):
    """stmt : READ '(' loc ')' ';'"""
    if p[3]['kind'] == 'indirect':
        emit("ARMZ", temp_addr(), "temp <- endereço")
    emit("LEIT")
    store(p[3])


def p_stmt_block(p):
    '''stmt : block'''
