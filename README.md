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

O init e o passo do `for` podem ficar vazios, mas a condição é obrigatória:
`for (; i < n; )` é aceito, `for (;;)` não. A atribuição composta e o `++`/`--` funcionam também em
elemento de arranjo (`a[i] += 1`), campo de registro (`r.c--`) e destino de
ponteiro (`#p *= 3`). `break` dentro de `for` sai do laço sem executar o passo.

Nenhuma instrução nova foi acrescentada ao alvo: o código gerado usa só
instruções que o MEPA já executava. O banco de testes confere isso comparando o
código do açúcar com o da forma escrita por extenso.

A especificação completa (léxico, gramática e semântica) está em
[docs/Extensao_LucasMerlo.pdf](docs/Extensao_LucasMerlo.pdf).

## Instalação

Requisitos: Python 3 (testado com o 3.12; o código não usa nada posterior ao
3.8, mas não foi executado em versões anteriores à 3.12). Java 8 ou superior só
é necessário para regerar o gabarito da referência (opcional).

```bash
git clone https://github.com/Lucasmsstf123/Compiladores_LucasMerlo.git
cd Compiladores_LucasMerlo
python -m pip install -r requirements.txt     # instala o PLY 3.11
python tests/run_corpus.py                    # deve terminar com "TUDO OK"
```

O interpretador MEPA já vem na pasta `mepa/`; não há mais nada a instalar.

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

As opções se combinam, por exemplo `--all --run`. No PowerShell, use
`--in=ARQ` em vez de `< ARQ`, que o PowerShell não aceita. Exemplo com o
programa de demonstração, que lê 6 números, ordena e imprime o resultado:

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
3. **Extras** (`tests/extras`): blocos aninhados, ponteiros, registros, `read`
   em elemento de matriz e o Fibonacci do Lab 3, com entrada e saída esperadas;
   e erros novos.
4. **Trilha A** (`tests/trilha` e `demo/`): programas com `for`, atribuição
   composta, `++` e `--` executados no MEPA; erros de tipo e de escopo da
   extensão; e equivalências: o açúcar gera as mesmas instruções que a forma
   escrita por extenso.
5. **Ferramentas**: um erro de execução no MEPA é detectado (o MEPA termina com
   código 0 mesmo quando falha), e `--tree` funciona num programa vazio.

Os quatro programas do corpus com constantes reais compilam igual à
referência, mas não são executados: o MEPA 5.0 só aceita argumentos inteiros.

Para regerar o gabarito a partir do `uc-compilador.jar`:
`python tests/gerar_referencia.py`.

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `uc.py` | linha de comando do compilador |
| `ucc/` | o compilador, um módulo por fase; a extensão está em `ucc/gramatica/trilha_a.py` |
| `docs/Extensao_LucasMerlo.pdf` | especificação da extensão: léxico, gramática e semântica |
| `docs/Arquitetura_LucasMerlo.pdf` | onde a extensão se encaixa no compilador |
| `docs/Proposta_LucasMerlo.pdf` | proposta de trilha: escopo mínimo, desejado e riscos |
| `docs/Conformidade_LucasMerlo.pdf` | prova de conformidade com o corpus e mensagens comparadas à referência |
| `docs/Relato_Reflexivo_LucasMerlo.pdf` | relato reflexivo sobre o desenvolvimento |
| `docs/DeclaracaoIA_LucasMerlo.pdf` | declaração de uso de IA |
| `demo/` | programas do vídeo: `ordena.uc` (demonstração) e `cobertura.uc` (todas as fases), com saída esperada |
| `mepa/` | interpretador MEPA 5.0 (fornecido pela disciplina) |
| `uc-compilador.jar` | compilador de referência (usado só para gerar o gabarito) |
| `tests/` | corpus, gabarito, programas extras, programas da trilha e scripts de teste |
