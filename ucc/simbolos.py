# Tabela de símbolos (Lab 2): um ambiente por escopo, encadeado ao anterior.

from .erros import CompileError


class Id:
    def __init__(self, name, type_, offset):
        self.name, self.type, self.offset = name, type_, offset


class Env:
    def __init__(self, prev=None):
        self.table, self.prev = {}, prev
        self.usage = 0          # memória do escopo, liberada pelo DMEM

    def put(self, name, id_):
        if name in self.table:
            raise CompileError(f"erro semântico: variável redeclarada '{name}'")
        self.table[name] = id_

    def get(self, name):
        env = self
        while env is not None:
            if name in env.table:
                return env.table[name]
            env = env.prev
        return None
