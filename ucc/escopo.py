# Escopos e tabela de símbolos, usados pelos blocos { } e pelo for.

from .codigo import emit
from .erros import CompileError, fail
from .estado import st
from .simbolos import Env, Id
from .tipos import Pointer


def open_scope(kind, line, temp=None):
    st.scope_count += 1
    env = Env(st.top)
    st.blocks.append({'env': env, 'prev_top': st.top, 'offset': st.offset, 'temp': temp,
                      'label': f"{kind} {st.scope_count} (linha {line})"})
    st.top = env


def close_scope():
    ctx = st.blocks.pop()
    if ctx['env'].usage:
        emit("DMEM", ctx['env'].usage)
    st.top = ctx['prev_top']
    st.offset = ctx['offset']    # o espaço liberado pelo DMEM é reutilizado


def declare(line, name, type_):
    try:
        st.top.put(name, Id(name, type_, st.offset))
    except CompileError as e:
        fail(line, str(e))
    st.symbols.append({'escopo': st.blocks[-1]['label'], 'nome': name, 'tipo': str(type_),
                       'largura': type_.width, 'endereco': st.offset, 'linha': line})
    emit("AMEM", type_.width, f"{name} address: {st.offset}")
    st.top.usage += type_.width
    st.offset += type_.width
    return st.top.table[name]


def reserve_temp():
    # Slot de ponteiro do bloco, usado por ARMI/CRVI nos acessos indiretos.
    # Ocupa espaço na pilha, então avança o deslocamento.
    st.blocks[-1]['temp'] = st.offset
    st.symbols.append({'escopo': st.blocks[-1]['label'], 'nome': '(temp)', 'tipo': 'ponteiro',
                       'largura': 4, 'endereco': st.offset, 'linha': None})
    emit("AMEM", 4, "temp (ponteiro)")
    st.top.usage += 4
    st.offset += 4


def temp_addr():
    return f"0,{st.blocks[-1]['temp']}"


def lookup(line, name):
    id_ = st.top.get(name)
    if id_ is None:
        fail(line, f"erro semântico: variável '{name}' não declarada")
    return id_


def need_pointer(line, name):
    id_ = lookup(line, name)
    if not isinstance(id_.type, Pointer):
        fail(line, f"erro semântico: a variável '{name}' não é um ponteiro")
    return id_
