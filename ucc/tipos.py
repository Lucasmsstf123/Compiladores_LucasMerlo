# Sistema de tipos (Lab 2), com arranjos, ponteiros e registros.


class Type:
    def __init__(self, name, width):
        self.name = name
        self.width = width

    def matches(self, other):
        return self is other

    def __repr__(self):
        return self.name


Char = Type('char', 1)
Bool = Type('bool', 1)
Int = Type('int', 4)
Float = Type('float', 8)


class Array(Type):
    def __init__(self, of, size):
        super().__init__(f"{of}[{size}]", of.width * size)
        self.of, self.size = of, size

    def matches(self, other):
        return (isinstance(other, Array) and self.size == other.size
                and self.of.matches(other.of))


class Pointer(Type):
    def __init__(self, of):
        super().__init__(f"#{of}", 4)
        self.of = of

    def matches(self, other):
        return isinstance(other, Pointer) and self.of.matches(other.of)


class Record(Type):
    # Campos num ambiente próprio, com deslocamento a partir de 0.

    def __init__(self, env, width):
        fields = ", ".join(f"{i.type} {n}" for n, i in env.table.items())
        super().__init__(f"record{{{fields}}}", width)
        self.env = env

    def matches(self, other):
        # equivalência estrutural: mesmos campos, na mesma ordem
        if not isinstance(other, Record):
            return False
        a, b = list(self.env.table.items()), list(other.env.table.items())
        return len(a) == len(b) and all(
            na == nb and ia.type.matches(ib.type) for (na, ia), (nb, ib) in zip(a, b))


def is_numeric(t):
    return t is Char or t is Int or t is Float


def max_type(a, b):
    # None se algum dos dois não for numérico.
    if not (is_numeric(a) and is_numeric(b)):
        return None
    if a is Float or b is Float:
        return Float
    if a is Int or b is Int:
        return Int
    return Char
