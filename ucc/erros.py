class CompileError(Exception):
    # Erro no programa uC; a mensagem já traz a linha.
    pass


class GeneratorBug(Exception):
    # Erro interno do gerador: remendo esquecido ou repetido.
    pass


def fail(line, msg):
    raise CompileError(f"linha {line}: {msg}")
