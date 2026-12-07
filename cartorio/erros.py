"""Erros do compilador, com mensagens em tom de repartição.

Toda mensagem precisa trazer a classe do erro e a posição (linha e, quando
houver, coluna). O tom é piada; a informação é precisa.
"""
from __future__ import annotations


class ErroCartorio(Exception):
    classe = "Erro"

    def __init__(self, mensagem: str, linha: int | None = None, coluna: int | None = None):
        self.mensagem = mensagem
        self.linha = linha
        self.coluna = coluna
        super().__init__(str(self))

    def __str__(self) -> str:
        if self.linha is not None and self.coluna is not None:
            pos = f" (linha {self.linha}, coluna {self.coluna})"
        elif self.linha is not None:
            pos = f" (linha {self.linha})"
        else:
            pos = ""
        return f"{self.classe}{pos}: {self.mensagem}"


class ErroLexico(ErroCartorio):
    classe = "Erro léxico"


class ErroSintatico(ErroCartorio):
    classe = "Erro sintático"


class ErroSemantico(ErroCartorio):
    classe = "Erro semântico"


class ErroExecucao(ErroCartorio):
    classe = "Erro de execução"


class ErroInterno(ErroCartorio):
    """Duas vias redundantes discordaram. Isso é bug do compilador, não do
    programa do usuário: é o teste diferencial funcionando."""
    classe = "Erro interno (instâncias divergentes)"


class VariosErros(Exception):
    """Vários erros relatados numa só execução (ex.: modo pânico do LL(1))."""

    def __init__(self, erros: list[ErroCartorio]):
        self.erros = erros
        super().__init__("\n".join(str(e) for e in erros))
