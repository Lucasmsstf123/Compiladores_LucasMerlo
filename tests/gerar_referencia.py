#!/usr/bin/env python3
# Gera tests/esperado/*.mvp com o compilador de referência (uc-compilador.jar).
# Uso: python tests/gerar_referencia.py (requer Java 8+).

import pathlib
import shutil
import subprocess
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parent.parent
JAR = RAIZ / "uc-compilador.jar"
CORPUS = RAIZ / "tests" / "corpus"
ESPERADO = RAIZ / "tests" / "esperado"


def main():
    ESPERADO.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for fonte in sorted(CORPUS.glob("*.uc")):
            r = subprocess.run(["java", "-cp", str(JAR), "test.TestCompiler", str(fonte)],
                               cwd=tmp, capture_output=True, text=True)
            saida = pathlib.Path(tmp) / "mvpOutput.txt"
            if r.returncode != 0 or not saida.exists():
                print(f"FALHA  {fonte.name}: {r.stdout.strip()} {r.stderr.strip()}")
                return 1
            shutil.copy(saida, ESPERADO / (fonte.stem + ".mvp"))
            print(f"ok     {fonte.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
