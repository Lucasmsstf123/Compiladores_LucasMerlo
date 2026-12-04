#!/usr/bin/env python3
# Banco de testes. Uso: python tests/run_corpus.py [-v] (-v mostra as diferenças).
# Programas com constantes reais não são executados: o MEPA só aceita inteiros.

import io
import os
import pathlib
import re
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import uc  # noqa: E402

TESTS = RAIZ / "tests"
VERBOSE = "-v" in sys.argv


def compilar(fonte, estilo="ref"):
    # Devolve (linhas, None) ou (None, mensagem de erro).
    texto = fonte.read_text(encoding="utf-8")
    try:
        return uc.compile_source(texto, estilo), None
    except uc.CompileError as e:
        return None, str(e)


def instrucoes(linhas):
    # Para comparar: sem comentários, espaços extras e linhas vazias.
    out = []
    for linha in linhas:
        linha = linha.split(";")[0].strip()
        if linha:
            out.append(re.sub(r"\s+", " ", linha))
    return out


def usa_real(linhas):
    return any(re.match(r"\s*CRCT\s+\S*[.eE]", l) for l in linhas)


def executar(fonte, entrada=None):
    # Devolve (valores impressos, None) ou (None, erro).
    linhas, erro = compilar(fonte, "mepa")
    if erro:
        return None, erro
    # sem .in, lê de um arquivo vazio (nunca do teclado)
    ok, texto, msgs = uc.run_mepa(linhas, str(entrada) if entrada else os.devnull)
    if not ok:
        return None, f"erro no MEPA: {msgs}"
    return texto.split(), None


def esperado_de(arquivo):
    return arquivo.read_text().split() if arquivo.exists() else None


class Placar:
    def __init__(self, titulo):
        self.titulo, self.ok, self.total = titulo, 0, 0
        print(f"\n== {titulo}")

    def item(self, nome, passou, detalhe=""):
        self.total += 1
        self.ok += passou
        print(f"  {'PASS' if passou else 'FAIL'}  {nome:<28} {detalhe}")

    def resumo(self):
        return f"{self.titulo}: {self.ok}/{self.total}"


def testar_validos():
    placar = Placar("Corpus valido (13 programas da referencia)")
    for fonte in sorted((TESTS / "corpus").glob("*.uc")):
        linhas, erro = compilar(fonte)
        if erro:
            placar.item(fonte.name, False, f"rejeitado: {erro}")
            continue
        ref = (TESTS / "esperado" / (fonte.stem + ".mvp")).read_text(encoding="utf-8",
                                                                       errors="replace")
        nosso, deles = instrucoes(linhas), instrucoes(ref.splitlines())
        if nosso != deles:
            placar.item(fonte.name, False, "codigo MVP difere da referencia")
            if VERBOSE:
                import difflib
                for d in difflib.unified_diff(deles, nosso, "referencia", "nosso", lineterm=""):
                    print("        " + d)
            continue
        if usa_real(linhas):
            placar.item(fonte.name, True, "MVP = referencia (sem execucao: MEPA so aceita inteiros)")
            continue
        saida, erro = executar(fonte)
        esperado = esperado_de(TESTS / "esperado" / (fonte.stem + ".out"))
        if erro:
            placar.item(fonte.name, False, f"erro no MEPA: {erro}")
        elif esperado is not None and saida != esperado:
            placar.item(fonte.name, False, f"MEPA imprimiu {saida}, esperado {esperado}")
        else:
            placar.item(fonte.name, True, f"MVP = referencia, MEPA -> {' '.join(saida) or '(sem saida)'}")
    return placar


def testar_erros(pasta, titulo):
    placar = Placar(titulo)
    for fonte in sorted(pasta.glob("*.uc")):
        linhas, erro = compilar(fonte)
        if erro is None:
            placar.item(fonte.name, False, "deveria ter sido rejeitado")
        else:
            placar.item(fonte.name, "linha" in erro, erro)
    return placar


def testar_execucao(pastas, titulo):
    # Usa *.in como entrada e compara a saída com *.out.
    placar = Placar(titulo)
    for fonte in sorted(f for pasta in pastas for f in pasta.glob("*.uc")):
        entrada = fonte.with_suffix(".in")
        saida, erro = executar(fonte, entrada if entrada.exists() else None)
        esperado = esperado_de(fonte.with_suffix(".out"))
        if erro:
            placar.item(fonte.name, False, erro)
        elif saida != esperado:
            placar.item(fonte.name, False, f"MEPA imprimiu {saida}, esperado {esperado}")
        else:
            placar.item(fonte.name, True, f"MEPA -> {' '.join(saida)}")
    return placar


# açúcar e forma por extenso têm de gerar as mesmas instruções
EQUIVALENCIAS = [
    ("x += e", "{ int x; int y; x += y * 2; }", "{ int x; int y; x = x + (y * 2); }"),
    ("x -= e", "{ int x; x -= 3; }", "{ int x; x = x - 3; }"),
    ("x *= e", "{ int x; int y; x *= y + 1; }", "{ int x; int y; x = x * (y + 1); }"),
    ("x /= e", "{ int x; x /= 2; }", "{ int x; x = x / 2; }"),
    ("x++", "{ int x; x++; }", "{ int x; x = x + 1; }"),
    ("x--", "{ int x; x--; }", "{ int x; x = x - 1; }"),
    ("for -> while",
     "{ int i; int s; for (i = 0; i < 3; i++) s += i; }",
     "{ int i; int s; i = 0; while (i < 3) { s = s + i; i = i + 1; } }"),
]


def sem_bloco(linhas):
    # A forma por extenso do for precisa de um bloco { } (AMEM/DMEM 4) que o for não abre.
    return [i for i in linhas if i not in ("AMEM 4", "DMEM 4")]


def testar_equivalencias():
    placar = Placar("Trilha A: acucar sintatico gera o mesmo codigo da forma por extenso")
    for nome, acucar, extenso in EQUIVALENCIAS:
        a = instrucoes(uc.compile_source(acucar))
        b = instrucoes(uc.compile_source(extenso))
        if nome.startswith("for"):
            a, b = sem_bloco(a), sem_bloco(b)
        placar.item(nome, a == b, "mesmas instrucoes" if a == b else f"{a} != {b}")
    return placar


def testar_ferramentas():
    # O MEPA sai com código 0 mesmo quando falha: run_mepa precisa perceber o erro.
    placar = Placar("Ferramentas: execucao no MEPA e saidas por fase")
    linhas = uc.compile_source("{ int x; int y; y = x + 1; print(y); }", "mepa")
    ok, _, msgs = uc.run_mepa(linhas, os.devnull)
    placar.item("variavel nao inicializada", not ok and "inv" in msgs, msgs or "erro nao detectado")
    # --tree num programa vazio mostra só a raiz
    from ucc.saidas import render_tree
    uc.compile_source("{ }")
    try:
        arvore = render_tree(uc.st.tree)
        placar.item("--tree em programa vazio", arvore == ["program"], " ".join(arvore))
    except Exception as e:  # noqa: BLE001
        placar.item("--tree em programa vazio", False, repr(e))
    return placar


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, io.UnsupportedOperation):
            pass
    placares = [
        testar_validos(),
        testar_erros(TESTS / "corpus" / "errors", "Corpus de erros (7 programas da referencia)"),
        testar_execucao([TESTS / "extras"], "Extras: blocos aninhados, ponteiros, registros, read indireto, Fibonacci"),
        testar_erros(TESTS / "extras" / "errors", "Extras: erros novos"),
        testar_execucao([TESTS / "trilha", RAIZ / "demo"], "Trilha A: for, +=, -=, *=, /=, ++, -- no MEPA"),
        testar_erros(TESTS / "trilha" / "errors", "Trilha A: erros"),
        testar_equivalencias(),
        testar_ferramentas(),
    ]
    print("\n== Resumo")
    for p in placares:
        print("  " + p.resumo())
    falhas = sum(p.total - p.ok for p in placares)
    print(f"  {'TUDO OK' if not falhas else f'{falhas} FALHA(S)'}")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
