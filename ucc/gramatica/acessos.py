# Acessos indiretos deixam um endereço na pilha: numa expressão, CONT lê o
# conteúdo; numa atribuição (comandos.py), o endereço vai para o temporário
# e a escrita é feita com ARMI.

from ..codigo import emit
from ..erros import fail
from ..escopo import lookup, need_pointer
from ..tipos import Array, Int, Pointer, Record


def field_of(line, rec_type, owner, field):
    if not isinstance(rec_type, Record):
        fail(line, f"erro semântico: a variável '{owner}' não é um registro")
    f = rec_type.env.table.get(field)
    if f is None:
        fail(line, f"erro semântico: campo '{field}' não encontrado no registro '{owner}'")
    return f


def index_step(line, acc, index_type):
    # Um nível de indexação: índice vezes a largura do elemento.
    arr = acc['type']
    if not isinstance(arr, Array):
        fail(line, f"erro semântico: a variável '{acc['name']}' não tem tantas dimensões")
    if index_type is not Int:
        fail(line, "erro semântico: o índice do arranjo deve ser inteiro")
    emit("INDX", arr.of.width)
    return {'name': acc['name'], 'type': arr.of}


def p_factor_addr(p):
    """factor : '&' ID"""
    id_ = lookup(p.lineno(2), p[2])
    emit("CREN", f"0,{id_.offset}", f"&{p[2]}")
    p[0] = Pointer(id_.type)


def p_factor_deref(p):
    """factor : '#' ID"""
    id_ = need_pointer(p.lineno(2), p[2])
    emit("CRVL", f"0,{id_.offset}", p[2])
    emit("CONT")
    p[0] = id_.type.of


def p_factor_indirect(p):
    '''factor : arr_ref
              | field_ref'''
    t = p[1]['type']
    if isinstance(t, Array):
        fail(p.lineno(1), f"erro semântico: acesso incompleto ao arranjo '{p[1]['name']}'")
    emit("CONT")
    p[0] = t


def p_arr_head(p):
    """arr_head : ID '['"""
    id_ = lookup(p.lineno(1), p[1])
    if not isinstance(id_.type, Array):
        fail(p.lineno(1), f"erro semântico: a variável '{p[1]}' não é um arranjo")
    emit("CREN", f"0,{id_.offset}", f"&{p[1]}[0]")
    p[0] = {'name': p[1], 'type': id_.type}


def p_arr_ref_first(p):
    """arr_ref : arr_head bool ']'"""
    p[0] = index_step(p.lineno(3), p[1], p[2])


def p_arr_ref_more(p):
    """arr_ref : arr_ref '[' bool ']'"""
    p[0] = index_step(p.lineno(2), p[1], p[3])


def p_field_ref(p):
    """field_ref : ID '.' ID"""
    id_ = lookup(p.lineno(1), p[1])
    f = field_of(p.lineno(1), id_.type, p[1], p[3])
    emit("CREN", f"0,{id_.offset}", f"&{p[1]}")
    emit("CRCT", f.offset)
    emit("INDX", 1)
    p[0] = {'name': f"{p[1]}.{p[3]}", 'type': f.type}


def p_field_ref_ptr(p):
    """field_ref : '#' ID '.' ID"""
    id_ = need_pointer(p.lineno(2), p[2])
    f = field_of(p.lineno(2), id_.type.of, p[2], p[4])
    emit("CRVL", f"0,{id_.offset}", p[2])
    emit("CRCT", f.offset)
    emit("INDX", 1)
    p[0] = {'name': f"#{p[2]}.{p[4]}", 'type': f.type}
