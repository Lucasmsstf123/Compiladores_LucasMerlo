#!/usr/bin/env python3
# Compilador uC -> código MVP (MEPA 5.0), com PLY e backpatch.
# ECOI2219 Compiladores - Módulo 5, Trilha A: for, atribuição composta, ++ e --.
#
# Só a linha de comando: o compilador está no pacote ucc/.

import os
import sys

from ucc import CompileError, GeneratorBug, compile_source, run_mepa, st
from ucc.autoteste import selftest
from ucc.lexico import tokenize
from ucc.saidas import render_symbols, render_tree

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
            for tok in tokenize(text):
                print(f"{tok.lineno:3} {tok.type:8} {tok.value!r}")
            if only_tokens:
                return 0
        style = 'mepa' if ('--mepa' in argv or run) else 'ref'
        lines = compile_source(text, style, strategy)
        if show['tree']:
            title("ÁRVORE DE DERIVAÇÃO (análise sintática)")
            print("\n".join(render_tree(st.tree, full_tree)))
        if show['symbols']:
            title("TABELA DE SÍMBOLOS (análise semântica)")
            print("\n".join(render_symbols(st.symbols)))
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
