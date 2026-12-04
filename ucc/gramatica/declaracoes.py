# Blocos e declarações (AMEM/DMEM).

from ..erros import CompileError, fail
from ..escopo import close_scope, declare, open_scope, reserve_temp
from ..estado import st
from ..simbolos import Env, Id
from ..tipos import Array, Bool, Char, Float, Int, Pointer, Record


def p_block(p):
    """block : block_start decls block_temp stmts '}'"""
    close_scope()


def p_block_start(p):
    """block_start : '{'"""
    open_scope("bloco", p.lineno(1))


def p_block_temp(p):
    '''block_temp : '''
    reserve_temp()


def p_decls_many(p):
    '''decls : decls decl'''


def p_decls_empty(p):
    '''decls : '''


def p_stmts_many(p):
    '''stmts : stmts stmt'''


def p_stmts_empty(p):
    '''stmts : '''


def p_type_int(p):
    '''type : INT'''
    p[0] = Int


def p_type_float(p):
    '''type : FLOAT'''
    p[0] = Float


def p_type_char(p):
    '''type : CHAR'''
    p[0] = Char


def p_type_bool(p):
    '''type : BOOL'''
    p[0] = Bool


def p_type_array(p):
    """type : type '[' NUM ']'"""
    # como na referência: int[3][4] é um arranjo de 4 elementos int[3]
    p[0] = Array(p[1], p[3])


def p_type_pointer(p):
    """type : type '#'"""
    p[0] = Pointer(p[1])


def p_type_record(p):
    """type : RECORD record_start decls '}'"""
    rec = st.records.pop()
    p[0] = Record(rec['env'], rec['offset'])


def p_record_start(p):
    """record_start : '{'"""
    st.records.append({'env': Env(), 'offset': 0})


# lista de declarados: int a, b, c;
def p_decl(p):
    """decl : type_head id_list ';'"""


def p_type_head(p):
    '''type_head : type'''
    st.decl_type = p[1]


def p_id_list_more(p):
    '''id_list : id_item ',' id_list'''


def p_id_list_last(p):
    '''id_list : id_item'''


def p_id_item(p):
    '''id_item : ID'''
    name, type_ = p[1], st.decl_type
    if st.records:
        # campo de registro: sem AMEM, só deslocamento dentro do registro
        rec = st.records[-1]
        try:
            rec['env'].put(name, Id(name, type_, rec['offset']))
        except CompileError as e:
            fail(p.lineno(1), str(e))
        st.symbols.append({'escopo': 'campo de registro', 'nome': name, 'tipo': str(type_),
                           'largura': type_.width, 'endereco': f"+{rec['offset']}",
                           'linha': p.lineno(1)})
        rec['offset'] += type_.width
        return
    declare(p.lineno(1), name, type_)
