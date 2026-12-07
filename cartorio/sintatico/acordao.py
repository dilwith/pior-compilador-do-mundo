"""Acórdão: as árvores das instâncias precisam ser idênticas.

Cada árvore é serializada (arvore.serializar) e as serializações são
comparadas caractere a caractere. Com burocracia >= 2, a comparação é
refeita de trás para frente "para garantir". O(N) vira O(N) × 2, e uma
divergência aponta bug real num dos analisadores.
"""
from __future__ import annotations

from .. import arvore
from ..carimbometro import carimbar
from ..config import Config
from ..erros import ErroInterno


def _iguais(a: str, b: str, de_tras_para_frente: bool) -> bool:
    if len(a) != len(b):
        return False
    indices = range(len(a) - 1, -1, -1) if de_tras_para_frente else range(len(a))
    for i in indices:
        carimbar()
        if a[i] != b[i]:
            return False
    return True


def julgar(arvores: dict[str, arvore.Programa], config: Config) -> arvore.Programa:
    nomes = list(arvores)
    textos = {n: arvore.serializar(a) for n, a in arvores.items()}
    referencia = nomes[0]
    for outro in nomes[1:]:
        for de_tras in (False, True) if config.piora(2) else (False,):
            if not _iguais(textos[referencia], textos[outro], de_tras):
                raise ErroInterno(f"a {referencia} e a {outro} chegaram a árvores diferentes.")
    return arvores[referencia]
