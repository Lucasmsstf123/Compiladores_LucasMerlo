# Estado de uma compilação, compartilhado pelas ações semânticas dos vários
# módulos e zerado por reset() antes de cada compilação.


class Estado:
    def __init__(self):
        self.reset()

    def reset(self):
        self.code = []              # dicts: op, arg, comment, labels, pending
        self.pending_labels = []    # rótulos à espera da próxima instrução
        self.label_count = 0
        self.top = None             # ambiente do escopo atual
        self.blocks = []            # escopos abertos: env, ambiente anterior, deslocamento, temp
        self.records = []           # registros em declaração
        self.offset = 0             # próximo endereço livre
        self.decl_type = None       # tipo de 'int a, b, c;'
        self.scope_count = 0
        self.ifs = []               # pendências do if (ou rótulos, com --if=stack)
        self.whiles = []            # laços abertos: rótulo de início e saídas
        self.if_strategy = 'backpatch'   # 'backpatch' ou 'stack' (Lab 3, Desafio 5.1)
        self.symbols = []           # declarações, para --symbols
        self.tree = None            # árvore de derivação, para --tree


st = Estado()
