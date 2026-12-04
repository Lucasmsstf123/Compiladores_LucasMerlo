# Símbolo inicial, INPP/PARA/FIM e erro de sintaxe.

from ..codigo import check_complete, emit
from ..erros import CompileError


def p_program(p):
    '''program : prog_start block'''
    emit("PARA")
    emit("FIM")
    check_complete()


def p_prog_start(p):
    '''prog_start : '''
    emit("INPP")


def p_error(p):
    if p is None:
        raise CompileError("erro sintatico: fim de arquivo inesperado")
    raise CompileError(f"linha {p.lineno}: erro de sintaxe: token inesperado {p.value!r}")
