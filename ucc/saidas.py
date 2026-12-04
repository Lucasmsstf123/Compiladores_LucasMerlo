# Saídas por fase: árvore de derivação (--tree) e tabela de símbolos (--symbols).
# Sem AST: trace() embrulha cada ação semântica para pendurar, no símbolo
# reduzido, um nó com os filhos da produção.

from .estado import st


class Node:
    def __init__(self, label, children=(), leaf=False):
        self.label, self.children, self.leaf = label, list(children), leaf


def trace(action):
    def traced(p):
        action(p)
        kids = []
        for s in p.slice[1:]:
            if hasattr(s, 'tree'):
                kids.append(s.tree)
            else:   # terminal
                text = repr(s.value) if s.type in ('ID', 'NUM', 'REAL', 'CHARLIT') else ""
                kids.append(Node(f"{s.type} {text}".strip() if text else repr(s.value), leaf=True))
        node = Node(p.slice[0].type, kids)
        p.slice[0].tree = node
        if p.slice[0].type == 'program':
            st.tree = node
    return traced


# cadeias de precedência com um filho só aparecem pelo último nível
EXPR_LEVELS = {'bool', 'join', 'equality', 'rel', 'expr', 'term', 'unary', 'factor'}
PUNCT = {"'('", "')'", "';'", "'{'", "'}'", "','", "'['", "']'"}


def simplify(node):
    # Resumo: tira pontuação e produções vazias, achata listas e encurta
    # cadeias de precedência.
    if node.leaf:
        return None if node.label in PUNCT else node
    kids = []
    for c in node.children:
        s = simplify(c)
        if s is None:
            continue
        if not s.leaf and s.label == node.label:
            kids.extend(s.children)          # stmts -> stmts stmt vira uma lista
        else:
            kids.append(s)
    if not kids:
        return None
    if node.label in EXPR_LEVELS and len(kids) == 1 \
            and kids[0].label.split(" ")[0] in EXPR_LEVELS:
        return kids[0]
    if len(kids) == 1 and kids[0].leaf:
        return Node(f"{node.label} ─ {kids[0].label}", leaf=True)
    return Node(node.label, kids)


def render_tree(node, full=False):
    # programa vazio ({ }): o resumo fica vazio e só a raiz aparece
    root = node if full else (simplify(node) or Node(node.label))
    out = [root.label]

    def walk(n, prefix):
        for i, c in enumerate(n.children):
            last = i == len(n.children) - 1
            out.append(prefix + ("└── " if last else "├── ") + c.label)
            if not c.leaf:
                walk(c, prefix + ("    " if last else "│   "))
    walk(root, "")
    return out


def render_symbols(symbols):
    rows = [("escopo", "nome", "tipo", "largura", "endereço", "linha")]
    for s in symbols:
        rows.append((s['escopo'], s['nome'], s['tipo'], str(s['largura']),
                     str(s['endereco']), "" if s['linha'] is None else str(s['linha'])))
    widths = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]

    def fmt(r):
        return "  ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip()
    return [fmt(rows[0]), "  ".join("-" * w for w in widths)] + [fmt(r) for r in rows[1:]]
