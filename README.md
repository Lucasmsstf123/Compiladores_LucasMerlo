# Compilador µC — ECOI2219, Módulo 5

Compilador da linguagem µC para código MVP (MEPA 5.0), escrito em Python com PLY:
análise léxica, sintática LALR, semântica com tabela de símbolos e síntese de
tipos, e geração de código com backpatch.

Trilha do Módulo 5: **A — Estender a linguagem (açúcar sintático)**.

## Requisitos

- Python 3.8 ou superior
- PLY: `python -m pip install ply`
- Java 8 ou superior, só para regerar o gabarito da referência (opcional)

## Uso

```bash
python lab3_gerador.py programa.uc            # código MVP, estilo da referência
python lab3_gerador.py programa.uc --mepa     # formato aceito pelo interpretador MEPA
python lab3_gerador.py programa.uc --tokens   # só a análise léxica
python lab3_gerador.py --selftest             # testes do backpatch e dos tipos
```

Para compilar e executar no MEPA:

```bash
python lab3_gerador.py fib.uc --mepa > fib.mepa
python mepa/mepa_pt.py --progfile fib.mepa --silent
```

## Testes de conformidade

```bash
python tests/run_corpus.py        # use -v para ver diferenças
```

O banco de testes verifica:

1. **Corpus válido** (`tests/corpus`, 13 programas da referência): compila, o
   código MVP é idêntico ao do compilador de referência (`tests/esperado/*.mvp`,
   ignorando comentários) e a execução no MEPA imprime o esperado.
2. **Corpus de erros** (`tests/corpus/errors`, 7 programas): é rejeitado, com a linha.
3. **Extras** (`tests/extras`): blocos aninhados, ponteiros, registros e `read`
   em elemento de matriz, com entrada e saída esperadas; e erros novos.

Os quatro programas do corpus com constantes reais compilam igual à
referência, mas não são executados: o MEPA 5.0 só aceita argumentos inteiros.

Para regerar o gabarito a partir do `uc-compilador.jar`:
`python tests/gerar_referencia.py`.

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `lab3_gerador.py` | o compilador |
| `mepa/` | interpretador MEPA 5.0 (fornecido pela disciplina) |
| `uc-compilador.jar` | compilador de referência (usado só para gerar o gabarito) |
| `tests/` | corpus, gabarito, programas extras e scripts de teste |
