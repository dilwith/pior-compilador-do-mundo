"""Gramáticas BNF lidas dos arquivos da raiz do repositório, e os conjuntos
FIRST e FOLLOW calculados por ponto fixo (aula de 28/09).

Os analisadores LL(1) e SLR são gerados a partir desses arquivos, e não
escritos à parte: é o critério "aderência à gramática proposta".
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ..carimbometro import carimbar

RAIZ = Path(__file__).resolve().parents[2]
VAZIO = "ε"
FIM = "$"


@dataclass(frozen=True)
class Producao:
    cabeca: str
    corpo: tuple[str, ...]  # () é a produção vazia

    def __str__(self) -> str:
        return f"{self.cabeca} -> {' '.join(self.corpo) or VAZIO}"


@dataclass
class Gramatica:
    producoes: list[Producao]
    inicial: str
    nao_terminais: set[str]

    def eh_terminal(self, simbolo: str) -> bool:
        return simbolo not in self.nao_terminais

    def de(self, cabeca: str) -> list[Producao]:
        return [p for p in self.producoes if p.cabeca == cabeca]


def carregar(nome_arquivo: str) -> Gramatica:
    """Lê o formato `Cabeca -> a B 'c' | ε`, com continuação de linha
    começando por `|`. Terminais entre aspas simples perdem as aspas."""
    producoes, cabeca = [], None
    for linha in (RAIZ / nome_arquivo).read_text(encoding="utf-8").splitlines():
        linha = linha.split("#", 1)[0].strip()
        if not linha:
            continue
        if "->" in linha:
            cabeca, corpo = (x.strip() for x in linha.split("->", 1))
        else:
            corpo = linha
        for alternativa in corpo.split("|"):
            simbolos = alternativa.split()
            if not simbolos:
                continue
            if simbolos == [VAZIO]:
                simbolos = []
            producoes.append(Producao(cabeca, tuple(s.strip("'") for s in simbolos)))
    return Gramatica(producoes, producoes[0].cabeca, {p.cabeca for p in producoes})


def first_de_sequencia(g: Gramatica, first: dict, sequencia) -> set[str]:
    resultado = set()
    for s in sequencia:
        carimbar()
        f = first[s] if s in g.nao_terminais else {s}
        resultado |= f - {VAZIO}
        if VAZIO not in f:
            return resultado
    resultado.add(VAZIO)
    return resultado


def calcular_first(g: Gramatica) -> dict[str, set[str]]:
    first = {a: set() for a in g.nao_terminais}
    mudou = True
    while mudou:
        mudou = False
        for p in g.producoes:
            f = first_de_sequencia(g, first, p.corpo)
            if not f <= first[p.cabeca]:
                first[p.cabeca] |= f
                mudou = True
    return first


def calcular_follow(g: Gramatica, first: dict) -> dict[str, set[str]]:
    follow = {a: set() for a in g.nao_terminais}
    follow[g.inicial].add(FIM)
    mudou = True
    while mudou:
        mudou = False
        for p in g.producoes:
            for i, s in enumerate(p.corpo):
                if s not in g.nao_terminais:
                    continue
                resto = first_de_sequencia(g, first, p.corpo[i + 1:])
                novos = resto - {VAZIO}
                if VAZIO in resto:
                    novos |= follow[p.cabeca]
                if not novos <= follow[s]:
                    follow[s] |= novos
                    mudou = True
    return follow
