# Cartório: o pior compilador do mundo

AED de CIC8011 Compiladores (PUC Goiás, 2026/2). Um compilador completo para
a mini-linguagem **Burocrês**, em que cada fase é uma repartição pública que
desconfia da anterior e refaz o trabalho dela. Ele passa por todas as fases
da disciplina e dá a resposta certa, mas é deliberadamente lento: cada fase
é assintoticamente pior que a versão de livro, e cada piora tem a
complexidade explicada no código.

A piora é só de custo. A saída é sempre idêntica à do modo `--eficiente`,
que desliga todas as pioras e serve de oráculo para os testes.

## Uso

Requer Python 3.12 ou mais novo, sem dependências externas. Nada de
bibliotecas de parsing (PLY, Lark, ANTLR) nem do módulo `re`: o grupo
implementou cada fase.

```
echo 5 | python -m cartorio exemplos/validos/fatorial.buro                  # burocracia 3 (padrão)
echo 5 | python -m cartorio exemplos/validos/fatorial.buro --eficiente      # modo honesto
echo 5 | python -m cartorio exemplos/validos/fatorial.buro --burocracia 5   # com fé pública
echo 5 | python -m cartorio exemplos/validos/fatorial.buro --pericia-stf    # confere com CYK
echo 5 | python -m cartorio exemplos/validos/fatorial.buro --mostrar-codigo # mostra o código gerado
python -m unittest discover -s testes -v                                    # bateria de testes (~30 s)
python ferramentas/medir_custos.py                                          # gera relatorio/custos.csv
```

A saída do programa vai para a saída padrão. Erros e o relatório do
Carimbômetro vão para a saída de erro:

```
resultado alto:
120

PROCESSO exemplos/validos/fatorial.buro (burocracia 3): DEFERIDO
Carimbômetro
  0 protocolo                   176.399 carimbos      0.003 s
  1 léxico                    8.213.308 carimbos      1.242 s
  2 sintático                    98.340 carimbos      0.153 s
  ...
```

## A linguagem Burocrês

```
PROCESSO fatorial
  OBS: comentário até o fim da linha
  DECLARO n COMO INTEIRO;
  DECLARO acumulado COMO INTEIRO;
  REQUEIRA n;                         OBS: lê um inteiro
  acumulado RECEBE 1;
  ENQUANTO n > 1 TRAMITE
    acumulado RECEBE acumulado * n;
    n RECEBE n - 1;
  FIMENQUANTO;
  SE acumulado > 100 DEFERIDO
    PUBLIQUE "resultado alto:";
  INDEFERIDO
    PUBLIQUE "resultado baixo:";
  FIMSE;
  PUBLIQUE acumulado;
ARQUIVESE.
```

Tipos `INTEIRO` e `LOGICO` (`VERDADE`, `MENTIRA`), operadores
`+ - * /` (divisão inteira, truncada em direção a zero),
`= <> < <= > >=` e `NAO`. Palavras reservadas são maiúsculas e
identificadores são minúsculos. Variáveis começam valendo 0 ou `MENTIRA`.

A gramática está em [`gramatica.ebnf`](gramatica.ebnf). As versões BNF de
onde os analisadores são gerados estão em
[`gramatica_ll1.bnf`](gramatica_ll1.bnf) (fatorada, sem recursão à
esquerda) e [`gramatica_slr.bnf`](gramatica_slr.bnf) (com recursão à
esquerda). Os testes conferem que a primeira não tem conflitos LL(1) e a
segunda não tem conflitos SLR.

## Arquitetura

| Fase | Módulo | Versão honesta | Pioras (nível de `--burocracia` em que ligam) |
| --- | --- | --- | --- |
| 0 Protocolo | `protocolo.py` | lê o arquivo uma vez | relê o arquivo inteiro a cada caractere, O(n²) (1); checksum do fonte antes de cada fase (2) |
| 1 Léxico | `lexico/` | regex → AFN de Thompson → AFD por subconjuntos → AFD mínimo, construído uma vez | concurso público de tokens, maximal munch por força bruta (1); segunda via com AFD escrito à mão (1); autômato refeito do zero a cada token (2); candidatos até o fim do arquivo (5) |
| 2 Sintático | `sintatico/` | LL(1) tabular com modo pânico | tribunal de três instâncias: retrocesso Θ(8^d), LL(1) e SLR, com acórdão (1); LL(1) recalcula FIRST/FOLLOW a cada consulta (2); acórdão compara de trás para frente (2); SLR reconstrói os itens LR(0) a cada shift (3); CYK com `--pericia-stf` |
| 3 Semântico | `semantico.py`, `tabela_simbolos.py` | tipos e escopo numa passada | hash constante h(x) = 42 (1); checagem em cascata (1); grafo de dependências por varredura (2); bubble sort a cada busca (3); arquivo morto: relê o fonte a cada uso de variável (3) |
| 4 Intermediário | `intermediario.py` | código de três endereços | constantes desdobradas em 1 + 1 + ... + 1 e cópias autenticadas (1); auditoria de cada conta (2); blocos básicos, grafo de fluxo e vivacidade calculados e ignorados (3) |
| 5 Geração e execução | `maquina_cartorio.py`, `peano.py` | máquina de pilha com inteiros e dicionário | inteiros de Peano, memória em via única, rótulos por busca linear (1); revalidação do programa a cada passo (2) |
| 7 Fé pública | `fe_publica.py` | — | reescreve o programa em Burocrês a partir da árvore, recompila do zero e exige código idêntico (4) |

Cada módulo começa com um comentário que explica a versão honesta, as
pioras e a complexidade de cada uma.

## Carimbômetro

`relatorio/custos.csv` mede o mesmo programa com tamanho crescente (k
atribuições). Carimbos = operações elementares contadas pelas fases.

| Atribuições | Caracteres | eficiente | burocracia 1 | burocracia 2 | burocracia 3 | burocracia 4 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 88 | 1.070 | 12.764 | 2.434.897 | 2.454.876 | 5.041.911 |
| 2 | 106 | 1.209 | 17.327 | 3.273.109 | 3.300.018 | 6.868.066 |
| 4 | 142 | 1.487 | 28.580 | 4.956.043 | 4.997.160 | 10.527.630 |
| 8 | 214 | 2.043 | 59.594 | 8.347.951 | 8.418.876 | 17.875.774 |
| 16 | 358 | 3.155 | 155.654 | 15.235.927 | 15.372.036 | 32.688.126 |
| 32 | 646 | 5.379 | 483.902 | 29.428.519 | 29.717.268 | 62.777.086 |

O modo eficiente cresce linearmente. A burocracia 1 cresce
quadraticamente (dominada pela releitura do arquivo a cada caractere). A
burocracia 2 é linear, mas com uma constante cerca de 5.000 vezes maior
(o autômato refeito a cada token). A burocracia 4 dobra tudo com a fé
pública.

## Estrutura

```
cartorio/                 o compilador (um módulo por fase)
gramatica*.ebnf / *.bnf   gramáticas
exemplos/validos/         .buro + .entrada + .saida esperada
exemplos/invalidos/       .buro + .erro (início esperado da mensagem)
testes/                   bateria de testes (unittest)
ferramentas/              medição de custos
relatorio/                relatório e dados de custo
```
