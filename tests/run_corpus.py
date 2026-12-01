#!/usr/bin/env python3
# Banco de testes. Uso: python tests/run_corpus.py [-v] (-v mostra as diferenças).
# Programas com constantes reais não são executados: o MEPA só aceita inteiros.

import io
import pathlib
import re
import subprocess
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import lab3_gerador as uc  # noqa: E402

TESTS = RAIZ / "tests"
MEPA = RAIZ / "mepa" / "mepa_pt.py"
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
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        prog, saida, msgs = tmp / "prog.mepa", tmp / "saida.txt", tmp / "msgs.txt"
        prog.write_text("\n".join(linhas) + "\n", encoding="utf-8")
        cmd = [sys.executable, str(MEPA), "--silent", f"--progfile={prog}",
               f"--outfile={saida}", f"--messfile={msgs}"]
        if entrada is not None:
            cmd.append(f"--infile={entrada}")
        r = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        texto = saida.read_text() if saida.exists() else ""
        if r.returncode != 0:
            return None, (r.stdout + r.stderr).strip()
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


def testar_extras():
    placar = Placar("Extras: blocos aninhados, ponteiros, registros, read indireto")
    for fonte in sorted((TESTS / "extras").glob("*.uc")):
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


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, io.UnsupportedOperation):
            pass
    placares = [
        testar_validos(),
        testar_erros(TESTS / "corpus" / "errors", "Corpus de erros (7 programas da referencia)"),
        testar_extras(),
        testar_erros(TESTS / "extras" / "errors", "Extras: erros novos"),
    ]
    print("\n== Resumo")
    for p in placares:
        print("  " + p.resumo())
    falhas = sum(p.total - p.ok for p in placares)
    print(f"  {'TUDO OK' if not falhas else f'{falhas} FALHA(S)'}")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
