"""Fase 2, Análise sintática: tribunal de três instâncias.

`analisar` devolve a árvore abstrata (arvore.Programa) ou lança
ErroSintatico / VariosErros.

Versão honesta: só a 2ª instância (LL(1) tabular) roda. O(t).

Burocracia >= 1: as três instâncias rodam e o acórdão exige que cheguem à
mesma árvore. Se o programa tem erro, o LL(1) relata (com modo pânico) e as
outras duas precisam rejeitar também; se alguma aceitar, é erro interno.
Com --pericia-stf, o CYK também precisa concordar.
"""
from __future__ import annotations

from .. import arvore
from ..config import Config
from ..erros import ErroCartorio, ErroInterno, VariosErros
from ..tokens import Token
from . import acordao, cyk, traducao
from .ll1 import AnalisadorLL1
from .retrocesso import AnalisadorRetrocesso, Rejeitado
from .slr import AnalisadorSLR


def analisar(tokens: list[Token], config: Config) -> arvore.Programa:
    try:
        arvore_ll1 = traducao.de_ll1(AnalisadorLL1(config).analisar(tokens))
        erro_ll1 = None
    except VariosErros as e:
        arvore_ll1, erro_ll1 = None, e

    if not config.piora(1) and not config.pericia_stf:
        if erro_ll1:
            raise erro_ll1
        return arvore_ll1

    veredictos: dict[str, arvore.Programa | None] = {"2ª instância (LL(1))": arvore_ll1}
    if config.piora(1):
        try:
            veredictos["1ª instância (retrocesso)"] = AnalisadorRetrocesso(tokens).analisar()
        except Rejeitado:
            veredictos["1ª instância (retrocesso)"] = None
        try:
            veredictos["3ª instância (SLR)"] = traducao.de_slr(AnalisadorSLR(config).analisar(tokens))
        except ErroCartorio:
            veredictos["3ª instância (SLR)"] = None
    if config.pericia_stf:
        aceito_stf = cyk.pertence(tokens)
        if aceito_stf != (arvore_ll1 is not None):
            raise ErroInterno("a perícia do STF (CYK) discordou da 2ª instância.")

    aceitaram = [n for n, a in veredictos.items() if a is not None]
    if erro_ll1:
        if aceitaram:
            raise ErroInterno(f"o LL(1) rejeitou o processo, mas {', '.join(aceitaram)} aceitou.")
        raise erro_ll1
    if len(aceitaram) != len(veredictos):
        recusaram = [n for n in veredictos if n not in aceitaram]
        raise ErroInterno(f"o LL(1) aceitou o processo, mas {', '.join(recusaram)} rejeitou.")
    return acordao.julgar(veredictos, config)
