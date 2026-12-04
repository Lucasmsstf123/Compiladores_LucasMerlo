# Controle com backpatch (Lab 3): if, if-else, while, do-while e break.

from ..codigo import backpatch, emit, emit_here, emit_marked, make_list, new_label
from ..erros import fail
from ..estado import st
from .expressoes import need_bool


def p_if_head(p):
    """if_head : IF '(' bool ')'"""
    need_bool(p.lineno(1), p[3])
    if st.if_strategy == 'stack':
        l1, l2 = new_label(), new_label()
        emit("DSVF", l1)
        st.ifs.append({'l1': l1, 'l2': l2})
    else:
        idx = emit_marked("DSVF")
        st.ifs.append({'falses': make_list(idx), 'exits': []})


def p_stmt_if(p):
    '''stmt : if_head stmt %prec IFX'''
    if st.if_strategy == 'stack':
        emit_here(st.ifs.pop()['l1'])
    else:
        l1 = new_label()
        emit_here(l1)
        backpatch(st.ifs.pop()['falses'], l1)


def p_if_else_head(p):
    '''if_else_head : if_head stmt ELSE'''
    if st.if_strategy == 'stack':
        ctx = st.ifs[-1]
        emit("DSVS", ctx['l2'])
        emit_here(ctx['l1'])
    else:
        idx = emit_marked("DSVS")
        st.ifs[-1]['exits'] = make_list(idx)
        l1 = new_label()
        emit_here(l1)
        backpatch(st.ifs[-1]['falses'], l1)


def p_stmt_if_else(p):
    '''stmt : if_else_head stmt'''
    if st.if_strategy == 'stack':
        emit_here(st.ifs.pop()['l2'])
    else:
        l2 = new_label()
        emit_here(l2)
        backpatch(st.ifs.pop()['exits'], l2)


def open_loop(begin_label):
    # depth: escopos abertos antes do laço; o break libera (DMEM) os de dentro.
    st.whiles.append({'begin': begin_label, 'exits': [], 'depth': len(st.blocks)})


def p_while_start(p):
    '''while_start : '''
    l1 = new_label()
    emit_here(l1)
    open_loop(l1)


def p_while_head(p):
    """while_head : WHILE '(' while_start bool ')'"""
    need_bool(p.lineno(1), p[4])
    idx = emit_marked("DSVF")
    st.whiles[-1]['exits'] += make_list(idx)


def p_stmt_while(p):
    '''stmt : while_head stmt'''
    w = st.whiles.pop()
    emit("DSVS", w['begin'])
    l2 = new_label()
    emit_here(l2)
    backpatch(w['exits'], l2)


def p_do_start(p):
    '''do_start : DO'''
    l1 = new_label()
    emit_here(l1)
    open_loop(l1)


def p_stmt_do_while(p):
    """stmt : do_start stmt WHILE '(' bool ')' ';'"""
    need_bool(p.lineno(3), p[5])
    w = st.whiles.pop()
    l2 = new_label()
    emit("DSVF", l2)
    emit("DSVS", w['begin'])
    emit_here(l2)
    backpatch(w['exits'], l2)


def p_stmt_break(p):
    """stmt : BREAK ';'"""
    if not st.whiles:
        fail(p.lineno(1), "erro semântico: break fora de um laço")
    w = st.whiles[-1]
    extra = sum(b['env'].usage for b in st.blocks[w['depth']:])
    if extra:
        emit("DMEM", extra, "break")
    idx = emit_marked("DSVS", "break")
    w['exits'].append(idx)
