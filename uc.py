#!/usr/bin/env python3
# Compilador uC -> código MVP (MEPA 5.0), com PLY e backpatch.
# ECOI2219 Compiladores - Módulo 5, Trilha A: for, atribuição composta, ++ e --.
#
# Organizacao do arquivo:
#     1. erros
#     2. sistema de tipos (Lab 2)
#     3. tabela de simbolos (Lab 2) e contexto de blocos
#     4. gerador: emit, emit_marked, patch, backpatch, emit_here, render
#     5. analisador lexico (Lab 2)
#     6. expressoes com sintese de tipos (Lab 2)
#     6b. acessos indiretos: arranjos, ponteiros e registros (Modulo 5)
#     7. blocos e declaracoes, com AMEM e DMEM
#     8. comandos de controle com backpatch: if, if-else, while, do-while, break
#     9. extensao da Trilha A: for, +=, -=, *=, /=, ++, --
#     10. saidas por fase: arvore, tabela de simbolos, execucao no MEPA

import os
import sys
import ply.lex as lex
import ply.yacc as yacc

USO = (
    'Uso:\n'
    '    python uc.py programa.uc              codigo MVP, rotulo em linha propria (estilo da referencia)\n'
    '    python uc.py programa.uc --mepa       rotulo e instrucao na mesma linha (formato do MEPA)\n'
    '    python uc.py programa.uc --tokens     fase lexica: lista de tokens\n'
    '    python uc.py programa.uc --tree       fase sintatica: arvore de derivacao (--tree=full sem resumir)\n'
    '    python uc.py programa.uc --symbols    fase semantica: tabela de simbolos\n'
    '    python uc.py programa.uc --all        todas as fases acima, mais o codigo MVP\n'
    '    python uc.py programa.uc --run        compila e executa no MEPA (entrada pelo teclado)\n'
    '    python uc.py programa.uc --in=ARQ     idem, com a entrada lida do arquivo ARQ\n'
    '    python uc.py programa.uc --if=stack   if-else com pilha de rotulos (Lab 3, Desafio 5.1)\n'
    '    python uc.py --selftest               testes do backpatch e dos tipos\n'
)


# 1. Erros
class CompileError(Exception):
    # Erro no programa uC; a mensagem já traz a linha.
    pass


class GeneratorBug(Exception):
    # Erro interno do gerador: remendo esquecido ou repetido.
    pass


def fail(line, msg):
    raise CompileError(f"linha {line}: {msg}")


# 2. Sistema de tipos
class Type:
    def __init__(self, name, width):
        self.name = name
        self.width = width

    def matches(self, other):
        return self is other

    def __repr__(self):
        return self.name


Char = Type('char', 1)
Bool = Type('bool', 1)
Int = Type('int', 4)
Float = Type('float', 8)


class Array(Type):
    def __init__(self, of, size):
        super().__init__(f"{of}[{size}]", of.width * size)
        self.of, self.size = of, size

    def matches(self, other):
        return (isinstance(other, Array) and self.size == other.size
                and self.of.matches(other.of))


class Pointer(Type):
    def __init__(self, of):
        super().__init__(f"#{of}", 4)
        self.of = of

    def matches(self, other):
        return isinstance(other, Pointer) and self.of.matches(other.of)


class Record(Type):
    # Campos num ambiente próprio, com deslocamento a partir de 0.

    def __init__(self, env, width):
        fields = ", ".join(f"{i.type} {n}" for n, i in env.table.items())
        super().__init__(f"record{{{fields}}}", width)
        self.env = env

    def matches(self, other):
        # equivalência estrutural: mesmos campos, na mesma ordem
        if not isinstance(other, Record):
            return False
        a, b = list(self.env.table.items()), list(other.env.table.items())
        return len(a) == len(b) and all(
            na == nb and ia.type.matches(ib.type) for (na, ia), (nb, ib) in zip(a, b))


def is_numeric(t):
    return t is Char or t is Int or t is Float


def max_type(a, b):
    # None se algum dos dois não for numérico.
    if not (is_numeric(a) and is_numeric(b)):
        return None
    if a is Float or b is Float:
        return Float
    if a is Int or b is Int:
        return Int
    return Char


# 3. Tabela de simbolos e contexto de blocos
class Id:
    def __init__(self, name, type_, offset):
        self.name, self.type, self.offset = name, type_, offset


class Env:
    def __init__(self, prev=None):
        self.table, self.prev = {}, prev
        self.usage = 0

    def put(self, name, id_):
        if name in self.table:
            raise CompileError(f"erro semântico: variável redeclarada '{name}'")
        self.table[name] = id_

    def get(self, name):
        env = self
        while env is not None:
            if name in env.table:
                return env.table[name]
            env = env.prev
        return None


TOP = None          # ambiente do escopo atual
BLOCKS = []         # escopos abertos: env, ambiente anterior, temp
RECORDS = []        # registros em declaração
OFFSET = 0          # próximo endereço livre
DECL_TYPE = None    # tipo de 'int a, b, c;'
LABEL_COUNT = 0
IFS = []            # pendências do if (ou rótulos, com --if=stack)
WHILES = []         # laços abertos: rótulo de início e saídas
IF_STRATEGY = 'backpatch'     # 'backpatch' ou 'stack' (Lab 3, Desafio 5.1)
SYMBOLS = []        # declarações, para --symbols
TREE = None         # árvore de derivação, para --tree
SCOPE_COUNT = 0


# 4. Gerador de codigo
CODE = []
PENDING_LABELS = []      # rótulos à espera da próxima instrução


def new_label():
    global LABEL_COUNT
    LABEL_COUNT += 1
    return f"L{LABEL_COUNT}"


def emit(op, arg=None, comment=""):
    # Os rótulos pendentes ficam presos à instrução emitida.
    CODE.append({'op': op, 'arg': arg, 'comment': comment,
                 'labels': list(PENDING_LABELS), 'pending': False})
    PENDING_LABELS.clear()
    return len(CODE) - 1


def emit_marked(op, comment=""):
    idx = emit(op, None, comment)
    CODE[idx]['pending'] = True
    return idx


def make_list(idx):
    return [idx]


def patch(idx, label):
    ins = CODE[idx]
    if not ins['pending']:
        raise GeneratorBug(
            f"instrucao {idx} ({ins['op']}) ja foi remendada com {ins['arg']}")
    ins['arg'] = label
    ins['pending'] = False


def backpatch(lst, label):
    for idx in lst:
        patch(idx, label)


def emit_here(label):
    PENDING_LABELS.append(label)


def check_complete():
    for i, ins in enumerate(CODE):
        if ins['pending']:
            raise GeneratorBug(f"instrucao {i} ({ins['op']}) ficou sem destino")
    if PENDING_LABELS:
        raise GeneratorBug(f"rotulos sem instrucao: {PENDING_LABELS}")


def render(style='ref'):
    out = []
    for ins in CODE:
        text = ins['op'] + (f" {ins['arg']}" if ins['arg'] is not None else "")
        if ins['comment']:
            text += f"\t; {ins['comment']}"
        labels = ins['labels']
        if style == 'ref':
            out.extend(f"{lab}:" for lab in labels)
            out.append("    " + text)
        else:
            out.extend(f"{lab}: NADA" for lab in labels[:-1])
            out.append(f"{labels[-1]}: {text}" if labels else "    " + text)
    return out


# 5. Analisador lexico
reserved = {
    'if': 'IF', 'else': 'ELSE', 'while': 'WHILE', 'do': 'DO', 'for': 'FOR',
    'break': 'BREAK', 'print': 'PRINT', 'read': 'READ',
    'true': 'TRUE', 'false': 'FALSE',
    'int': 'INT', 'float': 'FLOAT', 'char': 'CHAR', 'bool': 'BOOL',
    'record': 'RECORD',
}

tokens = [
    'ID', 'NUM', 'REAL', 'CHARLIT',
    'EQ', 'NE', 'LE', 'GE', 'AND', 'OR', 'NOT',
    'LT', 'GT', 'ASSIGN',
    'PLUS', 'MINUS', 'TIMES', 'DIVIDE',
    'PLUSEQ', 'MINUSEQ', 'TIMESEQ', 'DIVEQ', 'INC', 'DEC',     # Trilha A
] + list(reserved.values())

# '&' não conflita com '&&': o PLY só tenta os literais quando nenhuma regra casa
literals = '{}();,[]#&.'

t_ignore = ' \t\r'

t_EQ = r'=='
t_NE = r'!='
t_LE = r'<='
t_GE = r'>='
t_AND = r'&&'
t_OR = r'\|\|'
t_NOT = r'!'
t_LT = r'<'
t_GT = r'>'
t_ASSIGN = r'='
t_PLUS = r'\+'
t_MINUS = r'-'
t_TIMES = r'\*'
t_DIVIDE = r'/'
# Trilha A. As regras-string são tentadas da mais longa para a mais curta:
# '++' e '+=' antes de '+'.
t_INC = r'\+\+'
t_DEC = r'--'
t_PLUSEQ = r'\+='
t_MINUSEQ = r'-='
t_TIMESEQ = r'\*='
t_DIVEQ = r'/='


# regras-função: tentadas na ordem do arquivo
def t_comment_line(t):
    r'//[^\n]*'


def t_comment_block(t):
    r'/\*[\s\S]*?\*/'
    t.lexer.lineno += t.value.count('\n')


def t_comment_open(t):
    r'/\*'
    fail(t.lexer.lineno, "erro léxico: comentário não fechado")


def t_BADEXP(t):
    r'(\d+\.\d+|\d+)[eE](?![+-]?\d)[+-]?'
    fail(t.lexer.lineno, f"erro léxico: expoente sem dígitos em '{t.value}'")


def t_REAL(t):
    r'\d+\.\d+([eE][+-]?\d+)?|\d+[eE][+-]?\d+'
    t.value = float(t.value)
    return t


def t_NUM(t):
    r'\d+'
    t.value = int(t.value)
    return t


ESCAPES = {'n': 10, 't': 9, 'r': 13, '0': 0, '\\': 92, "'": 39}


def t_CHARLIT(t):
    r"'(\\[ntr0\\']|[^'\\\n])'"
    body = t.value[1:-1]
    t.value = ESCAPES[body[1]] if body[0] == '\\' else ord(body)
    return t


def t_ID(t):
    r'[a-zA-Z_][a-zA-Z0-9_]*'
    t.type = reserved.get(t.value, 'ID')
    return t


def t_newline(t):
    r'\n+'
    t.lexer.lineno += len(t.value)


def t_error(t):
    fail(t.lexer.lineno, f"erro léxico: caractere ilegal {t.value[0]!r}")


# 6. Expressoes com sintese de tipos
precedence = (
    ('nonassoc', 'IFX'),
    ('nonassoc', 'ELSE'),
)

start = 'program'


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


def p_program(p):
    '''program : prog_start block'''
    emit("PARA")
    emit("FIM")
    check_complete()


def p_prog_start(p):
    '''prog_start : '''
    emit("INPP")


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
    id_ = TOP.get(p[1])
    if id_ is None:
        fail(p.lineno(1), f"erro semântico: variável '{p[1]}' não declarada")
    emit("CRVL", f"0,{id_.offset}", p[1])
    p[0] = id_.type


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


# 6b. Acessos indiretos: arranjos, ponteiros e registros
# Deixam um endereço na pilha: CONT lê o conteúdo; numa atribuição, o
# endereço vai para o temporário e a escrita é feita com ARMI.
def lookup(line, name):
    id_ = TOP.get(name)
    if id_ is None:
        fail(line, f"erro semântico: variável '{name}' não declarada")
    return id_


def need_pointer(line, name):
    id_ = lookup(line, name)
    if not isinstance(id_.type, Pointer):
        fail(line, f"erro semântico: a variável '{name}' não é um ponteiro")
    return id_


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


# 7. Blocos e declaracoes
def open_scope(kind, line, temp=None):
    global TOP, SCOPE_COUNT
    SCOPE_COUNT += 1
    env = Env(TOP)
    BLOCKS.append({'env': env, 'prev_top': TOP, 'offset': OFFSET, 'temp': temp,
                   'label': f"{kind} {SCOPE_COUNT} (linha {line})"})
    TOP = env


def close_scope():
    global TOP, OFFSET
    ctx = BLOCKS.pop()
    if ctx['env'].usage:
        emit("DMEM", ctx['env'].usage)
    TOP = ctx['prev_top']
    OFFSET = ctx['offset']    # o espaço liberado pelo DMEM é reutilizado


def declare(line, name, type_):
    global OFFSET
    try:
        TOP.put(name, Id(name, type_, OFFSET))
    except CompileError as e:
        fail(line, str(e))
    SYMBOLS.append({'escopo': BLOCKS[-1]['label'], 'nome': name, 'tipo': str(type_),
                    'largura': type_.width, 'endereco': OFFSET, 'linha': line})
    emit("AMEM", type_.width, f"{name} address: {OFFSET}")
    TOP.usage += type_.width
    OFFSET += type_.width
    return TOP.table[name]


def p_block(p):
    """block : block_start decls block_temp stmts '}'"""
    close_scope()


def p_block_start(p):
    """block_start : '{'"""
    open_scope("bloco", p.lineno(1))


def p_block_temp(p):
    '''block_temp : '''
    # slot de ponteiro para ARMI/CRVI; ocupa espaço na pilha, então avança o deslocamento
    global OFFSET
    BLOCKS[-1]['temp'] = OFFSET
    SYMBOLS.append({'escopo': BLOCKS[-1]['label'], 'nome': '(temp)', 'tipo': 'ponteiro',
                    'largura': 4, 'endereco': OFFSET, 'linha': None})
    emit("AMEM", 4, "temp (ponteiro)")
    TOP.usage += 4
    OFFSET += 4


def temp_addr():
    return f"0,{BLOCKS[-1]['temp']}"


def p_decls_many(p):
    '''decls : decls decl'''


def p_decls_empty(p):
    '''decls : '''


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
    rec = RECORDS.pop()
    p[0] = Record(rec['env'], rec['offset'])


def p_record_start(p):
    """record_start : '{'"""
    RECORDS.append({'env': Env(), 'offset': 0})


# lista de declarados: int a, b, c;
def p_decl(p):
    """decl : type_head id_list ';'"""


def p_type_head(p):
    '''type_head : type'''
    global DECL_TYPE
    DECL_TYPE = p[1]


def p_id_list_more(p):
    '''id_list : id_item ',' id_list'''


def p_id_list_last(p):
    '''id_list : id_item'''


def p_id_item(p):
    '''id_item : ID'''
    name = p[1]
    if RECORDS:
        # campo de registro: sem AMEM, só deslocamento dentro do registro
        rec = RECORDS[-1]
        try:
            rec['env'].put(name, Id(name, DECL_TYPE, rec['offset']))
        except CompileError as e:
            fail(p.lineno(1), str(e))
        SYMBOLS.append({'escopo': 'campo de registro', 'nome': name, 'tipo': str(DECL_TYPE),
                        'largura': DECL_TYPE.width, 'endereco': f"+{rec['offset']}",
                        'linha': p.lineno(1)})
        rec['offset'] += DECL_TYPE.width
        return
    declare(p.lineno(1), name, DECL_TYPE)


def p_stmts_many(p):
    '''stmts : stmts stmt'''


def p_stmts_empty(p):
    '''stmts : '''


# loc 'direct' grava com ARMZ; 'indirect' já deixou o endereço na pilha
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


def check_assign(line, target, value):
    if not ((is_numeric(target) and is_numeric(value)) or target.matches(value)):
        incompat(line, target, value)


def store(loc):
    if loc['kind'] == 'direct':
        emit("ARMZ", f"0,{loc['id'].offset}", loc['name'])
    else:
        emit("ARMI", temp_addr(), f"{loc['name']} via temp")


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


# 8. Comandos de controle
def p_if_head(p):
    """if_head : IF '(' bool ')'"""
    need_bool(p.lineno(1), p[3])
    if IF_STRATEGY == 'stack':
        l1, l2 = new_label(), new_label()
        emit("DSVF", l1)
        IFS.append({'l1': l1, 'l2': l2})
    else:
        idx = emit_marked("DSVF")
        IFS.append({'falses': make_list(idx), 'exits': []})


def p_stmt_if(p):
    '''stmt : if_head stmt %prec IFX'''
    if IF_STRATEGY == 'stack':
        emit_here(IFS.pop()['l1'])
    else:
        l1 = new_label()
        emit_here(l1)
        backpatch(IFS.pop()['falses'], l1)


def p_if_else_head(p):
    '''if_else_head : if_head stmt ELSE'''
    if IF_STRATEGY == 'stack':
        ctx = IFS[-1]
        emit("DSVS", ctx['l2'])
        emit_here(ctx['l1'])
    else:
        idx = emit_marked("DSVS")
        IFS[-1]['exits'] = make_list(idx)
        l1 = new_label()
        emit_here(l1)
        backpatch(IFS[-1]['falses'], l1)


def p_stmt_if_else(p):
    '''stmt : if_else_head stmt'''
    if IF_STRATEGY == 'stack':
        emit_here(IFS.pop()['l2'])
    else:
        l2 = new_label()
        emit_here(l2)
        backpatch(IFS.pop()['exits'], l2)


def p_while_start(p):
    '''while_start : '''
    l1 = new_label()
    emit_here(l1)
    WHILES.append({'begin': l1, 'exits': [], 'depth': len(BLOCKS)})


def p_while_head(p):
    """while_head : WHILE '(' while_start bool ')'"""
    need_bool(p.lineno(1), p[4])
    idx = emit_marked("DSVF")
    WHILES[-1]['exits'] += make_list(idx)


def p_stmt_while(p):
    '''stmt : while_head stmt'''
    w = WHILES.pop()
    emit("DSVS", w['begin'])
    l2 = new_label()
    emit_here(l2)
    backpatch(w['exits'], l2)


def p_do_start(p):
    '''do_start : DO'''
    l1 = new_label()
    emit_here(l1)
    WHILES.append({'begin': l1, 'exits': [], 'depth': len(BLOCKS)})


def p_stmt_do_while(p):
    """stmt : do_start stmt WHILE '(' bool ')' ';'"""
    need_bool(p.lineno(3), p[5])
    w = WHILES.pop()
    l2 = new_label()
    emit("DSVF", l2)
    emit("DSVS", w['begin'])
    emit_here(l2)
    backpatch(w['exits'], l2)


def p_stmt_break(p):
    """stmt : BREAK ';'"""
    if not WHILES:
        fail(p.lineno(1), "erro semântico: break fora de um laço")
    w = WHILES[-1]
    extra = sum(b['env'].usage for b in BLOCKS[w['depth']:])
    if extra:
        emit("DMEM", extra, "break")
    idx = emit_marked("DSVS", "break")
    w['exits'].append(idx)


def p_error(p):
    if p is None:
        raise CompileError("erro sintatico: fim de arquivo inesperado")
    raise CompileError(f"linha {p.lineno}: erro de sintaxe: token inesperado {p.value!r}")


# 9. Extensão da Trilha A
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
    open_scope("for", p.lineno(1), temp=BLOCKS[-1]['temp'])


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
    WHILES.append({'begin': l1, 'exits': [], 'depth': len(BLOCKS)})


def p_for_cond(p):
    """for_cond : for_init bool ';'"""
    need_bool(p.lineno(3), p[2])
    idx = emit_marked("DSVF")
    WHILES[-1]['exits'] += make_list(idx)
    WHILES[-1]['step_start'] = len(CODE)


def p_for_step_empty(p):
    '''for_step : '''


def p_for_step(p):
    '''for_step : assign_expr'''


def p_for_head(p):
    """for_head : for_cond for_step ')'"""
    w = WHILES[-1]
    w['step'] = CODE[w['step_start']:]      # recorta o passo...
    del CODE[w['step_start']:]


def p_stmt_for(p):
    '''stmt : for_head stmt'''
    w = WHILES.pop()
    for k, ins in enumerate(w['step']):     # ...e cola depois do corpo
        if k == 0:
            ins['labels'] = list(PENDING_LABELS) + ins['labels']
            PENDING_LABELS.clear()
        CODE.append(ins)
    emit("DSVS", w['begin'])
    l2 = new_label()
    emit_here(l2)
    backpatch(w['exits'], l2)
    close_scope()                           # DMEM da variável de controle, se houver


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


def need_bool(line, t):
    if t is not Bool:
        fail(line, "erro semântico: a expressão não tem valor booleano")


# 10. Saídas por fase
# Sem AST: trace() embrulha cada ação semântica para pendurar, no símbolo
# reduzido, um nó com os filhos da produção.
class Node:
    def __init__(self, label, children=(), leaf=False):
        self.label, self.children, self.leaf = label, list(children), leaf


def trace(action):
    def traced(p):
        action(p)
        global TREE
        kids = []
        for s in p.slice[1:]:
            if hasattr(s, 'tree'):
                kids.append(s.tree)
            else:   # terminal
                text = repr(s.value) if s.type in ('ID', 'NUM', 'REAL', 'CHARLIT') else ""
                kids.append(Node(f"{s.type} {text}".strip() if text else repr(s.value), leaf=True))
        node = Node(p.slice[0].type, kids)
        p.slice[0].tree = node
        if p.slice[0].type == 'program':
            TREE = node
    return traced


# cadeias de precedência com um filho só aparecem pelo último nível
EXPR_LEVELS = {'bool', 'join', 'equality', 'rel', 'expr', 'term', 'unary', 'factor'}
PUNCT = {"'('", "')'", "';'", "'{'", "'}'", "','", "'['", "']'"}


def simplify(node):
    # Resumo: tira pontuação e produções vazias, achata listas e encurta
    # cadeias de precedência.
    if node.leaf:
        return None if node.label in PUNCT else node
    kids = []
    for c in node.children:
        s = simplify(c)
        if s is None:
            continue
        if not s.leaf and s.label == node.label:
            kids.extend(s.children)          # stmts -> stmts stmt vira uma lista
        else:
            kids.append(s)
    if not kids:
        return None
    if node.label in EXPR_LEVELS and len(kids) == 1 \
            and kids[0].label.split(" ")[0] in EXPR_LEVELS:
        return kids[0]
    if len(kids) == 1 and kids[0].leaf:
        return Node(f"{node.label} ─ {kids[0].label}", leaf=True)
    return Node(node.label, kids)


def render_tree(node, full=False):
    root = node if full else simplify(node)
    out = [root.label]

    def walk(n, prefix):
        for i, c in enumerate(n.children):
            last = i == len(n.children) - 1
            out.append(prefix + ("└── " if last else "├── ") + c.label)
            if not c.leaf:
                walk(c, prefix + ("    " if last else "│   "))
    walk(root, "")
    return out


def render_symbols():
    rows = [("escopo", "nome", "tipo", "largura", "endereço", "linha")]
    for s in SYMBOLS:
        rows.append((s['escopo'], s['nome'], s['tipo'], str(s['largura']),
                     str(s['endereco']), "" if s['linha'] is None else str(s['linha'])))
    widths = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
    fmt = lambda r: "  ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip()
    return [fmt(rows[0]), "  ".join("-" * w for w in widths)] + [fmt(r) for r in rows[1:]]


def run_mepa(lines, infile=None):
    # O MEPA sai com código 0 mesmo quando falha: o erro só aparece nas mensagens.
    # Devolve (ok, saída, erros).
    import os
    import subprocess
    import tempfile
    mepa = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mepa", "mepa_pt.py")
    with tempfile.TemporaryDirectory() as tmp:
        prog, out, msg = (os.path.join(tmp, n) for n in ("prog.mepa", "saida.txt", "msg.txt"))
        with open(prog, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        cmd = [sys.executable, mepa, "--silent", f"--progfile={prog}",
               f"--outfile={out}", f"--messfile={msg}"]
        if infile:
            cmd.append(f"--infile={infile}")
        r = subprocess.run(cmd, stdin=None if infile else sys.stdin, capture_output=False,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        saida = open(out).read() if os.path.exists(out) else ""
        msgs = (open(msg).read() if os.path.exists(msg) else "") + (r.stdout or "")
        erros = [l.strip() for l in msgs.splitlines()
                 if l.strip() and "executadas" not in l]
        return r.returncode == 0 and not erros, saida, "\n".join(erros)


# Execucao
def reset():
    global LABEL_COUNT, OFFSET, TOP, DECL_TYPE, TREE, SCOPE_COUNT
    LABEL_COUNT, OFFSET, TOP, DECL_TYPE, TREE, SCOPE_COUNT = 0, 0, None, None, None, 0
    for coll in (CODE, PENDING_LABELS, BLOCKS, RECORDS, IFS, WHILES, SYMBOLS):
        coll.clear()


def build():
    lexer = lex.lex(errorlog=lex.NullLogger())
    parser = yacc.yacc(debug=False, write_tables=False, errorlog=yacc.NullLogger())
    for prod in parser.productions:
        if prod.callable is not None:
            prod.callable = trace(prod.callable)
    return lexer, parser


def compile_source(text, style='ref', if_strategy='backpatch'):
    global IF_STRATEGY
    IF_STRATEGY = if_strategy
    reset()
    lexer, parser = build()
    parser.parse(text, lexer=lexer, tracking=True)
    return render(style)


def selftest():
    # --selftest: testes do backpatch e dos tipos, sem programa uC.
    results = []

    def check(name, cond):
        results.append(cond)
        print(("ok    " if cond else "FALHA ") + name)

    reset()
    emit("INPP")
    idx = emit_marked("DSVF")
    check("emit_marked devolve o indice da propria instrucao", idx == 1 and CODE[idx]['op'] == "DSVF")
    check("o desvio nasce pendente e sem destino", CODE[idx]['pending'] and CODE[idx]['arg'] is None)
    emit("CRCT", 1)
    patch(idx, "L1")
    check("patch preenche o destino e baixa a pendencia", CODE[idx]['arg'] == "L1" and not CODE[idx]['pending'])
    check("a instrucao seguinte nao foi tocada", CODE[2]['arg'] == 1)
    try:
        patch(idx, "L9")
        check("remendar duas vezes e recusado", False)
    except GeneratorBug:
        check("remendar duas vezes e recusado", CODE[idx]['arg'] == "L1")
    a, b = emit_marked("DSVS"), emit_marked("DSVS")
    backpatch([a, b], "L2")
    check("backpatch remenda todos os desvios da lista", CODE[a]['arg'] == CODE[b]['arg'] == "L2")
    reset()
    emit_here("L1")
    emit_here("L2")
    emit("PARA")
    check("emit_here prende dois rotulos a mesma instrucao", CODE[0]['labels'] == ["L1", "L2"])
    check("render mepa: o primeiro rotulo vira NADA", render('mepa') == ["L1: NADA", "L2: PARA"])
    reset()
    emit_marked("DSVF")
    try:
        check_complete()
        check("desvio esquecido e detectado no fim", False)
    except GeneratorBug:
        check("desvio esquecido e detectado no fim", True)
    a1, a2 = Array(Int, 3), Array(Int, 3)
    check("matches compara arranjos por estrutura", a1.matches(a2) and not (a1 == a2))
    check("max(char,int) e int", max_type(Char, Int) is Int)
    print(f"{sum(results)}/{len(results)}")
    reset()
    return 0 if all(results) else 1


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8')
        except Exception:
            pass
    if '--selftest' in argv:
        return selftest()
    paths = [a for a in argv[1:] if not a.startswith('--')]
    if not paths:
        print(USO)
        return 2
    strategy = 'stack' if '--if=stack' in argv else 'backpatch'
    every = '--all' in argv
    full_tree = '--tree=full' in argv
    show = {
        'tokens': every or '--tokens' in argv,
        'tree': every or '--tree' in argv or full_tree,
        'symbols': every or '--symbols' in argv,
    }
    # --in existe porque o PowerShell não aceita '< arquivo'
    infile = next((a.split('=', 1)[1] for a in argv if a.startswith('--in=')), None)
    if infile is not None and not os.path.exists(infile):
        print(f"arquivo de entrada não encontrado: {infile}", file=sys.stderr)
        return 2
    run = '--run' in argv or infile is not None
    only_tokens = show['tokens'] and not (show['tree'] or show['symbols'] or every or run)
    show['code'] = every or not (show['tokens'] or show['tree'] or show['symbols'] or run)

    def title(name):
        if every or run or sum(show.values()) > 1:
            print(f"\n=== {name} ===")

    try:
        try:
            text = open(paths[0], encoding='utf-8').read()
        except OSError:
            print(f"arquivo não encontrado: {paths[0]}", file=sys.stderr)
            return 2
        if show['tokens']:
            title("TOKENS (análise léxica)")
            reset()
            lexer = lex.lex(errorlog=lex.NullLogger())
            lexer.input(text)
            for tok in lexer:
                print(f"{tok.lineno:3} {tok.type:8} {tok.value!r}")
            if only_tokens:
                return 0
        style = 'mepa' if ('--mepa' in argv or run) else 'ref'
        lines = compile_source(text, style, strategy)
        if show['tree']:
            title("ÁRVORE DE DERIVAÇÃO (análise sintática)")
            print("\n".join(render_tree(TREE, full_tree)))
        if show['symbols']:
            title("TABELA DE SÍMBOLOS (análise semântica)")
            print("\n".join(render_symbols()))
        if show['code']:
            title("CÓDIGO MVP (geração de código)")
            print("\n".join(lines))
        if run:
            title("EXECUÇÃO NO MEPA")
            ok, saida, msgs = run_mepa(lines, infile)
            print(saida, end="" if saida.endswith("\n") or not saida else "\n")
            sys.stdout.flush()
            if not ok:
                print(f"MEPA terminou com erro: {msgs}", file=sys.stderr)
                return 4
        return 0
    except CompileError as e:
        print(e, file=sys.stderr)
        return 1
    except GeneratorBug as e:
        print(f"erro interno do gerador: {e}", file=sys.stderr)
        return 3


if __name__ == '__main__':
    sys.exit(main(sys.argv))
