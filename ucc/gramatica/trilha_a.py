# Trilha A: atribuição composta, ++, -- e for. Tudo é açúcar sintático: só
# instruções que o MEPA já executava (especificação em docs/Extensao_LucasMerlo.pdf).

from ..codigo import (backpatch, cut_from, emit, emit_here, emit_marked, make_list,
                      new_label, paste)
from ..erros import fail
from ..escopo import close_scope, declare, open_scope, temp_addr
from ..estado import st
from ..tipos import is_numeric
from .comandos import check_assign, store
from .controle import open_loop
from .expressoes import arith_check, need_bool

# x op= e equivale a x = x op (e): o valor antigo é carregado antes de e.
# Destino indireto: o endereço vai para o temporário e o valor antigo vem
# com CRVI, sem recalcular o índice.
COMPOUND_OPS = {'+=': 'SOMA', '-=': 'SUBT', '*=': 'MULT', '/=': 'DIVI'}


def load_old(loc):
    if loc['kind'] == 'direct':
        emit("CRVL", f"0,{loc['id'].offset}", loc['name'])
    else:
        emit("ARMZ", temp_addr(), "temp <- endereço")
        emit("CRVI", temp_addr(), f"{loc['name']} (valor atual)")


def need_numeric_target(line, loc, op):
    if not is_numeric(loc['type']):
        fail(line, f"erro semântico: '{op}' exige variável numérica, mas "
                   f"'{loc['name']}' é {loc['type']}")


def p_compound_head(p):
    '''compound_head : loc PLUSEQ
                     | loc MINUSEQ
                     | loc TIMESEQ
                     | loc DIVEQ'''
    need_numeric_target(p.lineno(2), p[1], p[2])
    load_old(p[1])
    p[0] = (p[1], p[2])


def p_assign_compound(p):
    '''assign_expr : compound_head bool'''
    loc, op = p[1]
    arith_check(p.lineno(1), loc['type'], p[2], COMPOUND_OPS[op])
    store(loc)


def p_assign_incdec(p):
    '''assign_expr : loc INC
                   | loc DEC'''
    # x++ e x-- são x += 1 e x -= 1, só como comando
    need_numeric_target(p.lineno(2), p[1], p[2])
    load_old(p[1])
    emit("CRCT", 1)
    emit("SOMA" if p[2] == '++' else "SUBT")
    store(p[1])


# for (init; cond; passo) corpo equivale a init; while (cond) { corpo passo }.
# O passo é lido antes do corpo, mas executa depois: o código dele é
# recortado logo após ser gerado e colado no fim do corpo. Uma variável
# declarada no init vive num escopo próprio do laço.
def p_for_scope(p):
    """for_scope : FOR '('"""
    # indiretos no cabeçalho usam o temporário do bloco externo
    open_scope("for", p.lineno(1), temp=st.blocks[-1]['temp'])


def p_for_decl_empty(p):
    '''for_decl : '''


def p_for_decl_assign(p):
    '''for_decl : assign_expr'''


def p_for_decl_var(p):
    '''for_decl : for_var ASSIGN bool'''
    check_assign(p.lineno(2), p[1]['type'], p[3])
    store(p[1])


def p_for_var(p):
    '''for_var : type ID'''
    id_ = declare(p.lineno(2), p[2], p[1])
    p[0] = {'kind': 'direct', 'id': id_, 'name': p[2], 'type': p[1]}


def p_for_init(p):
    """for_init : for_scope for_decl ';'"""
    l1 = new_label()
    emit_here(l1)
    open_loop(l1)


def p_for_cond(p):
    """for_cond : for_init bool ';'"""
    need_bool(p.lineno(3), p[2])
    idx = emit_marked("DSVF")
    st.whiles[-1]['exits'] += make_list(idx)
    st.whiles[-1]['step_start'] = len(st.code)


def p_for_step_empty(p):
    '''for_step : '''


def p_for_step(p):
    '''for_step : assign_expr'''


def p_for_head(p):
    """for_head : for_cond for_step ')'"""
    w = st.whiles[-1]
    w['step'] = cut_from(w['step_start'])      # recorta o passo...


def p_stmt_for(p):
    '''stmt : for_head stmt'''
    w = st.whiles.pop()
    paste(w['step'])                           # ...e cola depois do corpo
    emit("DSVS", w['begin'])
    l2 = new_label()
    emit_here(l2)
    backpatch(w['exits'], l2)
    close_scope()                              # DMEM da variável de controle, se houver
