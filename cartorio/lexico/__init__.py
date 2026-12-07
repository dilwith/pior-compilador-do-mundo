"""Fase 1, Análise léxica.

`analisar` devolve a lista de tokens terminada por um token de Classe.FIM,
ou lança ErroLexico com linha e coluna.

Versão honesta: AFD mínimo construído uma vez (afd.py) e percorrido uma
vez, com maximal munch. O(n).

Pioras:
- Concurso público de tokens (forca_bruta.py, burocracia >= 1). O(n · L²).
- Autômato refeito a cada token (afd.py, burocracia >= 2).
- Segunda via (segunda_via.py, burocracia >= 1).
"""
from __future__ import annotations

from ..config import Config
from ..erros import ErroInterno, ErroLexico
from ..tokens import Classe, Token
from . import afd as _afd
from .especificacao import DESCARTAR
from .forca_bruta import concurso
from .segunda_via import classificar


def _maior_prefixo(automato: _afd.AFD, fonte: str, i: int) -> tuple[int, str] | None:
    estado, j, aceito = automato.inicial, i, None
    while j < len(fonte):
        estado = automato.passo(estado, fonte[j])
        if estado is None:
            break
        j += 1
        if automato.aceitacao[estado] is not None:
            aceito = (j, automato.aceitacao[estado])
    return aceito


def _erro(fonte: str, i: int, linha: int, coluna: int) -> ErroLexico:
    c = fonte[i]
    if c == '"':
        return ErroLexico("texto aberto com aspas e não fechado na mesma linha. "
                          "Documento incompleto não pode ser protocolado.", linha, coluna)
    if "A" <= c <= "Z":
        j = i
        while j < len(fonte) and (fonte[j].isalnum() or fonte[j] == "_"):
            j += 1
        return ErroLexico(f"'{fonte[i:j]}' começa com maiúscula e não é palavra reservada. "
                          "Maiúsculas são de uso exclusivo do órgão.", linha, coluna)
    visivel = repr(c)[1:-1]
    return ErroLexico(f"o caractere '{visivel}' não consta no alfabeto oficial. "
                      "Favor comparecer com a documentação correta.", linha, coluna)


def analisar(fonte: str, config: Config) -> list[Token]:
    tokens: list[Token] = []
    i, linha, coluna = 0, 1, 1
    while i < len(fonte):
        if config.piora(2):
            automato = _afd.construir_afd()  # autômato refeito a cada token
        else:
            automato = _afd.afd_honesto()
        if config.piora(1):
            resultado = concurso(automato, fonte, i, ate_o_fim=config.piora(5))
        else:
            resultado = _maior_prefixo(automato, fonte, i)
        if resultado is None:
            raise _erro(fonte, i, linha, coluna)
        fim, classe = resultado
        lexema = fonte[i:fim]
        if classe not in DESCARTAR:
            if config.piora(1) and classificar(lexema) != classe:
                raise ErroInterno(f"a segunda via classificou {lexema!r} como "
                                  f"{classificar(lexema)}, e a primeira como {classe}.", linha, coluna)
            tokens.append(Token(Classe(classe), lexema, linha, coluna))
        for c in lexema:
            if c == "\n":
                linha, coluna = linha + 1, 1
            else:
                coluna += 1
        i = fim
    tokens.append(Token(Classe.FIM, "", linha, coluna))
    return tokens
