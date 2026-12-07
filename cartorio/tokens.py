"""Formato do token: a interface entre o léxico e o sintático."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Classe(Enum):
    RESERVADA = "RESERVADA"
    IDENT = "IDENT"
    NUMERO = "NUMERO"
    TEXTO = "TEXTO"
    OPERADOR = "OPERADOR"
    PONTUACAO = "PONTUACAO"
    FIM = "FIM"  # marcador de fim de arquivo ($)


RESERVADAS = frozenset({
    "PROCESSO", "ARQUIVESE", "DECLARO", "COMO", "INTEIRO", "LOGICO",
    "RECEBE", "SE", "DEFERIDO", "INDEFERIDO", "FIMSE", "ENQUANTO",
    "TRAMITE", "FIMENQUANTO", "PUBLIQUE", "REQUEIRA", "VERDADE",
    "MENTIRA", "NAO",
})

OPERADORES = ("<>", "<=", ">=", "+", "-", "*", "/", "=", "<", ">")
PONTUACAO = (";", "(", ")", ".")


@dataclass(frozen=True)
class Token:
    classe: Classe
    lexema: str
    linha: int
    coluna: int

    @property
    def terminal(self) -> str:
        """Nome do terminal como aparece nas gramáticas BNF: o próprio
        lexema para reservadas, operadores e pontuação, e o nome da classe
        para IDENT, NUMERO e TEXTO."""
        if self.classe in (Classe.IDENT, Classe.NUMERO, Classe.TEXTO):
            return self.classe.value
        if self.classe is Classe.FIM:
            return "$"
        return self.lexema
