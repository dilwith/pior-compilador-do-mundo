"""AFN -> AFD pela construção de subconjuntos, e AFD -> AFD mínimo.

Piora "Autômato refeito a cada token" (burocracia >= 2): em vez de
construir o AFD uma vez e reaproveitar, o léxico chama `construir_afd()`
para cada token. A construção de subconjuntos pode chegar a 2^|Q| estados
no pior caso, e pagamos esse custo t vezes.

O alfabeto é o conjunto de caracteres citados nas expressões mais um
símbolo especial OUTRO, que representa qualquer outro caractere. Isso
deixa o AFD finito mesmo aceitando qualquer caractere dentro de um texto.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..carimbometro import carimbar
from .especificacao import ESPECIFICACAO
from .regex import thompson

OUTRO = "<outro>"


@dataclass
class AFD:
    inicial: int
    transicoes: list  # estado -> {simbolo: estado}
    aceitacao: list  # estado -> classe | None
    alfabeto: frozenset

    def simbolo(self, c: str) -> str:
        return c if c in self.alfabeto else OUTRO

    def passo(self, estado: int, c: str) -> int | None:
        carimbar()
        return self.transicoes[estado].get(self.simbolo(c))


def _fecho(afn_vazias, estados) -> frozenset:
    """Fecho-ε por busca em profundidade."""
    pilha, fecho = list(estados), set(estados)
    while pilha:
        s = pilha.pop()
        for d in afn_vazias.get(s, ()):
            carimbar()
            if d not in fecho:
                fecho.add(d)
                pilha.append(d)
    return frozenset(fecho)


def subconjuntos(afn, inicio) -> AFD:
    alfabeto = set()
    vazias, rotuladas = {}, {}
    for origem, rotulo, destino in afn.transicoes:
        if rotulo is None:
            vazias.setdefault(origem, []).append(destino)
        else:
            rotuladas.setdefault(origem, []).append((rotulo, destino))
            alfabeto |= rotulo.chars
    simbolos = sorted(alfabeto) + [OUTRO]

    def classe_de(conjunto):
        melhores = [afn.aceitacao[s] for s in conjunto if s in afn.aceitacao]
        return min(melhores)[1] if melhores else None

    d0 = _fecho(vazias, {inicio})
    indice, estados, transicoes = {d0: 0}, [d0], [{}]
    i = 0
    while i < len(estados):
        atual = estados[i]
        for a in simbolos:
            movimento = set()
            for s in atual:
                for rotulo, destino in rotuladas.get(s, ()):
                    carimbar()
                    if rotulo.contem(a, OUTRO):
                        movimento.add(destino)
            if not movimento:
                continue
            novo = _fecho(vazias, movimento)
            if novo not in indice:
                indice[novo] = len(estados)
                estados.append(novo)
                transicoes.append({})
            transicoes[i][a] = indice[novo]
        i += 1
    return AFD(0, transicoes, [classe_de(e) for e in estados], frozenset(alfabeto))


def minimizar(afd: AFD) -> AFD:
    """Refinamento de partições (algoritmo de Moore). O estado morto fica
    implícito: transição ausente."""
    n = len(afd.transicoes)
    simbolos = sorted(afd.alfabeto) + [OUTRO]
    bloco = [str(afd.aceitacao[s]) for s in range(n)]
    while True:
        assinaturas = {}
        novo = []
        for s in range(n):
            carimbar(len(simbolos))
            chave = (bloco[s],) + tuple(
                bloco[afd.transicoes[s][a]] if a in afd.transicoes[s] else "-" for a in simbolos
            )
            novo.append(assinaturas.setdefault(chave, str(len(assinaturas))))
        if len(set(novo)) == len(set(bloco)):
            break
        bloco = novo
    numeros = {}
    for s in range(n):
        numeros.setdefault(bloco[s], len(numeros))
    transicoes = [dict() for _ in numeros]
    aceitacao = [None] * len(numeros)
    for s in range(n):
        b = numeros[bloco[s]]
        aceitacao[b] = afd.aceitacao[s]
        transicoes[b] = {a: numeros[bloco[d]] for a, d in afd.transicoes[s].items()}
    return AFD(numeros[bloco[afd.inicial]], transicoes, aceitacao, afd.alfabeto)


def construir_afd() -> AFD:
    """Expressões regulares -> AFN -> AFD -> AFD mínimo, do zero."""
    afn, inicio = thompson(ESPECIFICACAO)
    return minimizar(subconjuntos(afn, inicio))


_cache: AFD | None = None


def afd_honesto() -> AFD:
    """O AFD construído uma vez só, como manda o livro."""
    global _cache
    if _cache is None:
        _cache = construir_afd()
    return _cache
