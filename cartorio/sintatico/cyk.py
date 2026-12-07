"""Perícia do STF (opcional, --pericia-stf).

Converte gramatica_slr.bnf para a Forma Normal de Chomsky (toda produção
A -> B C ou A -> a) e decide se a sequência de terminais pertence à
linguagem com o algoritmo CYK: tabela triangular t × t em que cada célula
combina todas as divisões possíveis. O(t³ · |G|).

Passos da conversão: novo símbolo inicial; terminais em corpos longos
viram não terminais próprios; corpos longos são quebrados em pares; regras
vazias são eliminadas; regras unitárias são eliminadas.
"""
from __future__ import annotations

from ..carimbometro import carimbar
from ..tokens import Token
from .gramatica import carregar


def forma_normal_de_chomsky():
    g = carregar("gramatica_slr.bnf")
    inicial = "S0"
    regras = {(inicial, (g.inicial,))} | {(p.cabeca, p.corpo) for p in g.producoes}
    nao_terminais = g.nao_terminais | {inicial}

    # TERM: terminais em corpos de tamanho >= 2 viram T<terminal>.
    novas = set()
    for cabeca, corpo in regras:
        if len(corpo) >= 2:
            corpo2 = []
            for s in corpo:
                if s not in nao_terminais:
                    novas.add((f"T<{s}>", (s,)))
                    s = f"T<{s}>"
                corpo2.append(s)
            corpo = tuple(corpo2)
        novas.add((cabeca, corpo))
    regras = novas
    nao_terminais |= {c for c, _ in regras}

    # BIN: A -> X1 X2 ... Xn vira A -> X1 A_1, A_1 -> X2 A_2, ...
    novas, contador = set(), 0
    for cabeca, corpo in sorted(regras):
        atual = cabeca
        while len(corpo) > 2:
            contador += 1
            auxiliar = f"{cabeca}_{contador}"
            novas.add((atual, (corpo[0], auxiliar)))
            atual, corpo = auxiliar, corpo[1:]
        novas.add((atual, corpo))
    regras = novas
    nao_terminais |= {c for c, _ in regras}

    # DEL: elimina regras vazias.
    anulaveis, mudou = set(), True
    while mudou:
        mudou = False
        for cabeca, corpo in regras:
            if cabeca not in anulaveis and all(s in anulaveis for s in corpo):
                anulaveis.add(cabeca)
                mudou = True
    novas = set()
    for cabeca, corpo in regras:
        if len(corpo) == 2:
            a, b = corpo
            novas.add((cabeca, corpo))
            if a in anulaveis:
                novas.add((cabeca, (b,)))
            if b in anulaveis:
                novas.add((cabeca, (a,)))
        elif corpo:
            novas.add((cabeca, corpo))
    regras = novas

    # UNIT: A -> B vira A -> (corpos não unitários de B), pelo fecho unitário.
    unitarias = {(c, corpo[0]) for c, corpo in regras if len(corpo) == 1 and corpo[0] in nao_terminais}
    fecho = {a: {a} for a in nao_terminais}
    mudou = True
    while mudou:
        mudou = False
        for a, b in unitarias:
            for x in nao_terminais:
                if a in fecho[x] and not fecho[b] <= fecho[x]:
                    fecho[x] |= fecho[b]
                    mudou = True
    finais = set()
    for x in nao_terminais:
        for cabeca, corpo in regras:
            if cabeca in fecho[x] and not (len(corpo) == 1 and corpo[0] in nao_terminais):
                finais.add((x, corpo))
    return inicial, finais


def pertence(tokens: list[Token]) -> bool:
    inicial, regras = forma_normal_de_chomsky()
    palavra = [t.terminal for t in tokens if t.terminal != "$"]
    n = len(palavra)
    if n == 0:
        return False
    por_terminal, por_par = {}, {}
    for cabeca, corpo in regras:
        if len(corpo) == 1:
            por_terminal.setdefault(corpo[0], set()).add(cabeca)
        else:
            por_par.setdefault(corpo, set()).add(cabeca)
    # tabela[i][l] = não terminais que geram palavra[i : i + l + 1]
    tabela = [[set() for _ in range(n - i)] for i in range(n)]
    for i, a in enumerate(palavra):
        tabela[i][0] = set(por_terminal.get(a, ()))
    for comprimento in range(2, n + 1):
        for i in range(n - comprimento + 1):
            celula = tabela[i][comprimento - 1]
            for k in range(1, comprimento):
                esquerda, direita = tabela[i][k - 1], tabela[i + k][comprimento - k - 1]
                carimbar()
                for b in esquerda:
                    for c in direita:
                        celula |= por_par.get((b, c), set())
    return inicial in tabela[0][n - 1]
