# Cartório: o pior compilador do mundo

**Relatório técnico da AED, CIC8011 Compiladores, PUC Goiás, 2026/2.**
Integrantes: *(preencher)*.

> Rascunho. Os números vêm de `ferramentas/medir_custos.py` e da bateria de
> testes; as seções de dificuldades e aprendizados devem ser reescritas
> pelo grupo com a experiência de cada um.

## 1. A linguagem proposta

Burocrês é uma mini-linguagem imperativa temática: o programa é um
"processo" que tramita por um cartório. Ela tem dois tipos (`INTEIRO` e
`LOGICO`), variáveis declaradas, expressões aritméticas, relacionais e
lógicas com precedência, atribuição (`RECEBE`), condicional
(`SE ... DEFERIDO ... INDEFERIDO ... FIMSE;`), repetição
(`ENQUANTO ... TRAMITE ... FIMENQUANTO;`), entrada (`REQUEIRA`) e saída
(`PUBLIQUE`). Palavras reservadas são maiúsculas e identificadores são
minúsculos, o que elimina ambiguidade entre as duas classes no léxico.

Os tokens formam 6 classes (reservada, identificador, número, texto,
operador, pontuação), cada uma definida por uma expressão regular em
`cartorio/lexico/especificacao.py`. A gramática está em `gramatica.ebnf`,
com duas versões BNF da mesma linguagem: uma fatorada e sem recursão à
esquerda, para o analisador LL(1), e outra recursiva à esquerda, para o
SLR.

## 2. Arquitetura

O compilador é uma esteira de fases. A árvore abstrata é a interface entre
a análise e a síntese; o código de três endereços é a interface entre a
síntese e a geração para a máquina de pilha, que o próprio compilador
interpreta.

1. **Protocolo:** lê o fonte.
2. **Léxico:** expressões regulares → AFN de Thompson → AFD pela construção
   de subconjuntos → AFD mínimo (Moore), com maximal munch. 88 estados no
   AFD mínimo.
3. **Sintático:** LL(1) tabular gerado de `gramatica_ll1.bnf`, com
   recuperação em modo pânico; SLR gerado de `gramatica_slr.bnf` (78
   estados LR(0)); descendente recursivo com retrocesso, escrito à mão. A
   árvore de derivação é traduzida para a árvore abstrata por regras
   semânticas (tradução dirigida pela sintaxe).
4. **Semântico:** tabela de símbolos, escopo e verificação de tipos, com o
   tipo como atributo sintetizado.
5. **Intermediário:** código de três endereços com temporários e rótulos.
6. **Geração e execução:** tradução para a Máquina de Cartório, uma máquina
   de pilha com 22 instruções.

Um parâmetro `--burocracia 1..5` liga as pioras em camadas, e `--eficiente`
desliga todas. O Carimbômetro conta operações elementares por fase.

## 3. Decisões de implementação: as pioras

A regra do projeto é que a piora seja só de custo. Toda execução no modo
burocrático tem de produzir exatamente a mesma saída do modo eficiente, e
os testes conferem isso em todos os exemplos. A segunda regra é que cada
piora tenha complexidade explicável. A terceira é que nada seja aleatório
ou possa não terminar, por isso descartamos ideias como bogosort na
ordenação topológica.

| Fase | Piora | Normal | Nosso |
| --- | --- | --- | --- |
| Protocolo | Relê o arquivo inteiro para obter cada caractere | O(n) | O(n²) |
| Léxico | Concurso público: todo prefixo até o fim da linha é lido inteiro pelo AFD | O(n) | O(t · L²) |
| Léxico | Autômato refeito do zero a cada token | 1 construção | t construções |
| Léxico | Segunda via: outro léxico, escrito à mão, confere cada lexema | 1 léxico | 2 léxicos |
| Sintático | 1ª instância: retrocesso sem memoização, alternativa longa primeiro | O(t) | Θ(8^d) |
| Sintático | 2ª instância: FIRST e FOLLOW recalculados a cada consulta à tabela | O(1) por token | O(\|G\|²) por token |
| Sintático | 3ª instância: coleção LR(0) reconstruída a cada shift | 1 construção | t construções |
| Sintático | Acórdão: as três árvores precisam ser idênticas | — | O(N) × 2 |
| Sintático | Perícia do STF (opcional): Forma Normal de Chomsky + CYK | O(t) | O(t³ · \|G\|) |
| Semântico | Tabela hash com h(x) = 42 e bubble sort a cada busca | O(1) | O(m²) por busca |
| Semântico | Tipo recalculado do zero em cada nó (sem guardar o atributo) | O(N) | O(N · altura) |
| Semântico | Ordenação topológica que avalia um atributo por varredura | O(A + E) | O(A²) |
| Semântico | Arquivo morto: relê o fonte a cada uso de variável | O(1) | O(usos · n) |
| Intermediário | Constante k desdobrada em 1 + 1 + ... + 1 | 1 instrução | k instruções |
| Intermediário | Cópias autenticadas e auditoria de cada conta | — | ~3× instruções |
| Intermediário | Vivacidade calculada e ignorada | — | ponto fixo |
| Execução | Inteiros de Peano (listas encadeadas) | O(1) | soma O(a + b), produto O(a · b) |
| Execução | Memória copiada a cada escrita; revalidação a cada passo | O(1) | O(V); O(P) por passo |
| Fé pública | Reescreve o programa a partir da árvore e recompila tudo | 1 compilação | 2 compilações |

O caso mais didático é o retrocesso. Com `expressao → soma op_rel soma |
soma`, `soma → termo op soma | termo` e `termo → fator op termo | fator`,
quando a alternativa longa falha a curta reanalisa tudo. Dentro de um par
de parênteses isso acontece nos três níveis, então
C(d) = 2 · 2 · 2 · C(d − 1) = 8 · C(d − 1). O teste
`test_retrocesso_cresce_oito_vezes_por_nivel` mede a razão entre níveis
consecutivos e encontra 8.

## 4. Exemplos de execução

Fatorial com entrada 7, modo eficiente, com `--mostrar-codigo` (trecho do
código de três endereços):

```
  le 'n'
  %t1 = 1
  acumulado = %t1
  L1:
  %t2 = n
  %t3 = 1
  %t4 = %t2 > %t3
  if not %t4 goto L2
  ...
```

Saída: `resultado alto:` e `5040`.

Programa com três erros de sintaxe (`exemplos/invalidos/sintatico_varios_erros.buro`).
O modo pânico relata os três numa execução só:

```
Erro sintático (linha 4, coluna 3): esperava ';' e recebeu 'PUBLIQUE'. Processo devolvido para correção.
Erro sintático (linha 5, coluna 12): recebeu '*' quando esperava um de: (, IDENT, MENTIRA, NAO, NUMERO, VERDADE. Processo devolvido para correção.
Erro sintático (linha 9, coluna 1): esperava ';' e recebeu 'ARQUIVESE'. Processo devolvido para correção.
```

Erros léxicos, semânticos e de execução:

```
Erro léxico (linha 3, coluna 14): o caractere '@' não consta no alfabeto oficial. Favor comparecer com a documentação correta.
Erro semântico (linha 4): 'ok' é LOGICO e não pode receber INTEIRO.
Erro de execução (linha 4): divisão por zero indeferida.
```

Custo do mesmo programa com tamanho crescente (carimbos):

| Atribuições | eficiente | burocracia 1 | burocracia 2 | burocracia 4 |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 1.070 | 12.764 | 2.434.897 | 5.041.911 |
| 8 | 2.043 | 59.594 | 8.347.951 | 17.875.774 |
| 32 | 5.379 | 483.902 | 29.428.519 | 62.777.086 |

O modo eficiente cresce linearmente; a burocracia 1 cresce
quadraticamente; a burocracia 2 é linear com constante cerca de 5.000
vezes maior; a fé pública dobra o total.

## 5. Dificuldades e aprendizados

- **A redundância achou um bug de verdade.** Na primeira execução com as
  três instâncias, o acórdão acusou que o SLR e o LL(1) chegavam a árvores
  diferentes no fatorial. O tradutor da árvore do SLR esperava 9 filhos na
  produção do `SE` com `INDEFERIDO`, que tem 8, e descartava o bloco do
  `INDEFERIDO`. A piada (três tribunais que precisam concordar) é uma
  técnica real, programação em N versões ou teste diferencial.
- **Duas gramáticas, uma linguagem.** A gramática LL(1) gera árvores
  "tortas" (`Soma → Termo SomaLinha`); foi preciso um atributo herdado para
  montar a soma associativa à esquerda. A SLR, recursiva à esquerda, já
  sai na forma certa.
- **Recuperação de erros.** No modo pânico, um não terminal anulável sem
  entrada na tabela passou a usar a produção vazia, para o erro aparecer
  no terminal esperado ("esperava ';'") em vez de uma lista genérica. Erros
  no mesmo token são suprimidos para não relatar cascatas.
- **"Pior possível" não tem fim.** Sempre dá para piorar mais um laço.
  Por isso o critério virou: toda piora mantém o resultado, tem
  complexidade justificável e corresponde a um conteúdo da disciplina.
- *(cada integrante: acrescentar o que aprendeu na sua fase)*
