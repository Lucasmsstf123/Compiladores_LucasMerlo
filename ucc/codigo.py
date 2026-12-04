# Geração de código MVP: emissão, rótulos e backpatch (Lab 3).

from .erros import GeneratorBug
from .estado import st


def new_label():
    st.label_count += 1
    return f"L{st.label_count}"


def emit(op, arg=None, comment=""):
    # Os rótulos pendentes ficam presos à instrução emitida.
    st.code.append({'op': op, 'arg': arg, 'comment': comment,
                    'labels': list(st.pending_labels), 'pending': False})
    st.pending_labels.clear()
    return len(st.code) - 1


def emit_marked(op, comment=""):
    # Desvio sem destino, preenchido depois por backpatch.
    idx = emit(op, None, comment)
    st.code[idx]['pending'] = True
    return idx


def make_list(idx):
    return [idx]


def patch(idx, label):
    ins = st.code[idx]
    if not ins['pending']:
        raise GeneratorBug(
            f"instrucao {idx} ({ins['op']}) ja foi remendada com {ins['arg']}")
    ins['arg'] = label
    ins['pending'] = False


def backpatch(lst, label):
    for idx in lst:
        patch(idx, label)


def emit_here(label):
    # O rótulo fica preso à próxima instrução emitida.
    st.pending_labels.append(label)


def cut_from(idx):
    # Usado pelo for: o passo é recortado e colado depois do corpo.
    piece = st.code[idx:]
    del st.code[idx:]
    return piece


def paste(piece):
    # Rótulos pendentes passam para a primeira instrução colada.
    for k, ins in enumerate(piece):
        if k == 0:
            ins['labels'] = list(st.pending_labels) + ins['labels']
            st.pending_labels.clear()
        st.code.append(ins)


def check_complete():
    for i, ins in enumerate(st.code):
        if ins['pending']:
            raise GeneratorBug(f"instrucao {i} ({ins['op']}) ficou sem destino")
    if st.pending_labels:
        raise GeneratorBug(f"rotulos sem instrucao: {st.pending_labels}")


def render(style='ref'):
    # 'ref': rótulo em linha própria, como a referência; 'mepa': rótulo na linha
    # da instrução, como o interpretador exige.
    out = []
    for ins in st.code:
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
