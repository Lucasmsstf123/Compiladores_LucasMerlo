# Analisador léxico (Lab 2), com os tokens da Trilha A.

import ply.lex as lex

from .erros import fail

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


# regras-função: tentadas na ordem do arquivo, antes das regras-string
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


def build_lexer():
    import sys
    return lex.lex(module=sys.modules[__name__], errorlog=lex.NullLogger())


def tokenize(text):
    # Gerador: os tokens anteriores a um erro léxico chegam a ser exibidos.
    lexer = build_lexer()
    lexer.input(text)
    yield from lexer
