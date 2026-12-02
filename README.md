# Compilador µC — ECOI2219, Módulo 5

Compilador da linguagem µC para código MVP (MEPA 5.0), escrito em Python com PLY:
análise léxica, sintática LALR, semântica com tabela de símbolos e síntese de
tipos, e geração de código com backpatch.

Trilha do Módulo 5: **A — Estender a linguagem (açúcar sintático)**.

## O que a extensão acrescenta

| Construção | Exemplo | Equivale a |
|---|---|---|
| `for` | `for (i = 0; i < n; i++) corpo` | `i = 0; while (i < n) { corpo i++; }` |
| `for` com declaração | `for (int i = 0; i < n; i++) corpo` | idem, com `i` visível só dentro do laço |
| atribuição composta | `x += e`, `x -= e`, `x *= e`, `x /= e` | `x = x + (e)` etc. |
| incremento e decremento | `x++;`, `x--;` | `x = x + 1;`, `x = x - 1;` |

As três partes do cabeçalho do `for` podem ficar vazias, exceto a condição:
`for (; i < n; )`. A atribuição composta e o `++`/`--` funcionam também em
elemento de arranjo (`a[i] += 1`), campo de registro (`r.c--`) e destino de
ponteiro (`#p *= 3`). `break` dentro de `for` sai do laço sem executar o passo.

Nenhuma instrução nova foi acrescentada ao alvo: o código gerado usa só
instruções que o MEPA já executava. O banco de testes confere isso comparando o
código do açúcar com o da forma escrita por extenso.

## Requisitos

- Python 3.8 ou superior
- PLY: `python -m pip install ply`
- Java 8 ou superior, só para regerar o gabarito da referência (opcional)

## Uso

```bash
python uc.py programa.uc              # código MVP, estilo da referência
python uc.py programa.uc --mepa       # formato aceito pelo interpretador MEPA
python uc.py programa.uc --tokens     # fase léxica: tokens
python uc.py programa.uc --tree       # fase sintática: árvore de derivação (--tree=full sem resumo)
python uc.py programa.uc --symbols    # fase semântica: tabela de símbolos
python uc.py programa.uc --all        # todas as fases e o código MVP
python uc.py programa.uc --run        # compila e executa no MEPA (entrada pelo teclado)
python uc.py programa.uc --in=ARQ     # idem, com a entrada lida do arquivo ARQ
python uc.py --selftest               # testes do backpatch e dos tipos
```

As opções se combinam, por exemplo `--all --run`. No PowerShell, use `--in=ARQ` em vez de `< ARQ`, que o PowerShell não aceita. Exemplo com o programa de
demonstração, que lê 6 números, ordena e imprime o resultado:

```bash
python uc.py demo/ordena.uc --in=demo/ordena.in
```

## Testes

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
4. **Trilha A** (`tests/trilha` e `demo/`): programas com `for`, atribuição
   composta, `++` e `--` executados no MEPA; erros de tipo e de escopo da
   extensão; e equivalências: o açúcar gera as mesmas instruções que a forma
   escrita por extenso.

Os quatro programas do corpus com constantes reais compilam igual à
referência, mas não são executados: o MEPA 5.0 só aceita argumentos inteiros.

Para regerar o gabarito a partir do `uc-compilador.jar`:
`python tests/gerar_referencia.py`.

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `uc.py` | o compilador |
| `demo/` | programa de demonstração, com entrada e saída esperada |
| `mepa/` | interpretador MEPA 5.0 (fornecido pela disciplina) |
| `uc-compilador.jar` | compilador de referência (usado só para gerar o gabarito) |
| `tests/` | corpus, gabarito, programas extras, programas da trilha e scripts de teste |
