# Analisador LALR. O PLY lê a gramática de um único módulo, então
# grammar_namespace() junta nele as regras p_* de ucc/gramatica.

import types

import ply.yacc as yacc

from . import lexico
from .codigo import render
from .estado import st
from .gramatica import MODULOS
from .saidas import trace

precedence = (
    ('nonassoc', 'IFX'),     # if sem else: resolve o else pendente (Lab 3)
    ('nonassoc', 'ELSE'),
)

start = 'program'


def grammar_namespace():
    ns = types.ModuleType("ucc_gramatica")
    ns.__file__ = __file__
    ns.tokens = lexico.tokens
    ns.precedence = precedence
    ns.start = start
    seen = {}
    for mod in MODULOS:
        for name, obj in vars(mod).items():
            if name.startswith('p_') and callable(obj):
                if name in seen:
                    raise RuntimeError(f"regra {name} definida em {seen[name]} e {mod.__name__}")
                seen[name] = mod.__name__
                setattr(ns, name, obj)
    return ns


def build_parser():
    parser = yacc.yacc(module=grammar_namespace(), debug=False, write_tables=False,
                       errorlog=yacc.NullLogger())
    # embrulha cada ação para montar também a árvore de derivação
    for prod in parser.productions:
        if prod.callable is not None:
            prod.callable = trace(prod.callable)
    return parser


def compile_source(text, style='ref', if_strategy='backpatch'):
    # Depois da chamada, st.tree e st.symbols guardam a árvore e as declarações.
    st.reset()
    st.if_strategy = if_strategy
    lexer, parser = lexico.build_lexer(), build_parser()
    parser.parse(text, lexer=lexer, tracking=True)
    return render(style)
