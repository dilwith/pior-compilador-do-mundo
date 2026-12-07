"""Piora "Concurso público de tokens" (burocracia >= 1).

Maximal munch por força bruta: na posição i, cada prefixo fonte[i:j], até o
fim da linha, presta concurso. O AFD lê o candidato inteiro, mesmo depois
de saber que ele foi reprovado ("o cartório lê o documento inteiro antes de
indeferir"), e o maior aprovado vence. São L candidatos por posição e cada
leitura custa O(L): O(n) vira O(n · L²).

Com burocracia 5, os candidatos vão até o fim do arquivo, não da linha.
"""
from __future__ import annotations

from ..carimbometro import carimbar
from .afd import AFD


def avaliar_candidato(afd: AFD, candidato: str) -> str | None:
    estado = afd.inicial
    for c in candidato:
        if estado is None:
            carimbar()  # continua lendo, por desencargo de consciência
            continue
        estado = afd.passo(estado, c)
    return None if estado is None else afd.aceitacao[estado]


def concurso(afd: AFD, fonte: str, i: int, ate_o_fim: bool) -> tuple[int, str] | None:
    """Devolve (fim, classe) do maior prefixo aceito a partir de i."""
    if ate_o_fim:
        limite = len(fonte)
    else:
        quebra = fonte.find("\n", i)
        limite = len(fonte) if quebra == -1 else quebra + 1
    aprovado = None
    for j in range(i + 1, limite + 1):
        classe = avaliar_candidato(afd, fonte[i:j])
        if classe is not None:
            aprovado = (j, classe)
    return aprovado
