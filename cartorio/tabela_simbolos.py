"""Tabela de símbolos.

Versão honesta: dicionário do Python (tabela hash com boa função de
espalhamento). O(1) por busca.

Piora "Hash constante" (burocracia >= 1): tabela hash de verdade, com 64
baldes, mas com h(x) = 42. Todos os símbolos colidem no mesmo balde e a
busca vira linear, O(m). Com burocracia >= 3, o balde ainda é reordenado
com bubble sort a cada busca, "para facilitar a próxima consulta":
O(m²) por busca.
"""
from __future__ import annotations

from dataclasses import dataclass

from .carimbometro import carimbar
from .config import Config
from .erros import ErroSemantico

N_BALDES = 64


@dataclass
class Simbolo:
    nome: str
    tipo: str
    linha: int


def h(nome: str) -> int:
    return 42  # escolhida por sorteio público


class TabelaSimbolos:
    def __init__(self, config: Config):
        self.config = config
        self._dict: dict[str, Simbolo] = {}
        self._baldes: list[list[Simbolo]] = [[] for _ in range(N_BALDES)]

    def inserir(self, simbolo: Simbolo) -> None:
        anterior = self.buscar(simbolo.nome)
        if anterior is not None:
            raise ErroSemantico(f"'{simbolo.nome}' já possui cadastro desde a linha {anterior.linha}. "
                                "Segunda via de declaração não é emitida.", simbolo.linha)
        if self.config.piora(1):
            self._baldes[h(simbolo.nome)].append(simbolo)
        else:
            self._dict[simbolo.nome] = simbolo

    def buscar(self, nome: str) -> Simbolo | None:
        carimbar()
        if not self.config.piora(1):
            return self._dict.get(nome)
        balde = self._baldes[h(nome)]
        if self.config.piora(3):
            self._bubble_sort(balde)
        for s in balde:
            carimbar()
            if s.nome == nome:
                return s
        return None

    @staticmethod
    def _bubble_sort(balde: list[Simbolo]) -> None:
        for i in range(len(balde)):
            for j in range(len(balde) - 1 - i):
                carimbar()
                if balde[j].nome > balde[j + 1].nome:
                    balde[j], balde[j + 1] = balde[j + 1], balde[j]
