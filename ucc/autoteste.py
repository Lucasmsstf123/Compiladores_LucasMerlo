# --selftest: testes do backpatch e dos tipos, sem programa uC.

from .codigo import backpatch, check_complete, emit, emit_here, emit_marked, patch, render
from .erros import GeneratorBug
from .estado import st
from .tipos import Array, Char, Int, max_type


def selftest():
    results = []

    def check(name, cond):
        results.append(cond)
        print(("ok    " if cond else "FALHA ") + name)

    st.reset()
    emit("INPP")
    idx = emit_marked("DSVF")
    check("emit_marked devolve o indice da propria instrucao", idx == 1 and st.code[idx]['op'] == "DSVF")
    check("o desvio nasce pendente e sem destino", st.code[idx]['pending'] and st.code[idx]['arg'] is None)
    emit("CRCT", 1)
    patch(idx, "L1")
    check("patch preenche o destino e baixa a pendencia",
          st.code[idx]['arg'] == "L1" and not st.code[idx]['pending'])
    check("a instrucao seguinte nao foi tocada", st.code[2]['arg'] == 1)
    try:
        patch(idx, "L9")
        check("remendar duas vezes e recusado", False)
    except GeneratorBug:
        check("remendar duas vezes e recusado", st.code[idx]['arg'] == "L1")
    a, b = emit_marked("DSVS"), emit_marked("DSVS")
    backpatch([a, b], "L2")
    check("backpatch remenda todos os desvios da lista", st.code[a]['arg'] == st.code[b]['arg'] == "L2")
    st.reset()
    emit_here("L1")
    emit_here("L2")
    emit("PARA")
    check("emit_here prende dois rotulos a mesma instrucao", st.code[0]['labels'] == ["L1", "L2"])
    check("render mepa: o primeiro rotulo vira NADA", render('mepa') == ["L1: NADA", "L2: PARA"])
    st.reset()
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
    st.reset()
    return 0 if all(results) else 1
