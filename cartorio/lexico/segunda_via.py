"""Piora "Segunda via" (burocracia >= 1).

Um segundo léxico, independente do primeiro, escrito à mão como AFD com um
estado por variável e if/elif por transição (estilo "convertendo um AFD em
programa", aula de 24/08). Ele relê cada lexema sozinho e precisa chegar à
mesma classe que o léxico principal; se discordar, é erro interno.

Trabalho dobrado, mas também é teste diferencial de verdade.
"""
from __future__ import annotations

from ..carimbometro import carimbar
from ..tokens import OPERADORES, PONTUACAO, RESERVADAS


def classificar(lexema: str) -> str | None:
    if lexema in RESERVADAS:
        return "RESERVADA"
    if lexema in OPERADORES:
        return "OPERADOR"
    if lexema in PONTUACAO:
        return "PONTUACAO"
    estado = "inicio"
    for c in lexema:
        carimbar()
        if estado == "inicio":
            if c == "_" or "a" <= c <= "z":
                estado = "ident"
            elif "0" <= c <= "9":
                estado = "numero"
            elif c == '"':
                estado = "texto_aberto"
            else:
                return None
        elif estado == "ident":
            if not (c == "_" or "a" <= c <= "z" or "0" <= c <= "9"):
                return None
        elif estado == "numero":
            if not ("0" <= c <= "9"):
                return None
        elif estado == "texto_aberto":
            if c == '"':
                estado = "texto_fechado"
            elif c == "\n":
                return None
        elif estado == "texto_fechado":
            return None
    return {"ident": "IDENT", "numero": "NUMERO", "texto_fechado": "TEXTO"}.get(estado)
