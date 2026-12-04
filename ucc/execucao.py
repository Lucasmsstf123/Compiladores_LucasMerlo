# Execução do código gerado no interpretador MEPA 5.0 (pasta mepa/).

import os
import subprocess
import sys
import tempfile

MEPA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "mepa", "mepa_pt.py")


def run_mepa(lines, infile=None):
    # O MEPA sai com código 0 mesmo quando falha: o erro só aparece nas mensagens.
    # Devolve (ok, saída, erros). Sem infile, o programa lê do teclado.
    with tempfile.TemporaryDirectory() as tmp:
        prog, out, msg = (os.path.join(tmp, n) for n in ("prog.mepa", "saida.txt", "msg.txt"))
        with open(prog, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        cmd = [sys.executable, MEPA, "--silent", f"--progfile={prog}",
               f"--outfile={out}", f"--messfile={msg}"]
        if infile:
            cmd.append(f"--infile={infile}")
        r = subprocess.run(cmd, stdin=None if infile else sys.stdin,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        saida = open(out).read() if os.path.exists(out) else ""
        msgs = (open(msg).read() if os.path.exists(msg) else "") + (r.stdout or "")
        erros = [l.strip() for l in msgs.splitlines()
                 if l.strip() and "executadas" not in l]
        return r.returncode == 0 and not erros, saida, "\n".join(erros)
