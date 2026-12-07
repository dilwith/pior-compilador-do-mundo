"""Formato da árvore sintática abstrata: a interface entre o sintático, o
semântico e o código intermediário.

As três instâncias sintáticas precisam produzir exatamente esta árvore.
`serializar` gera o texto que o acórdão compara.
"""
from __future__ import annotations

from dataclasses import dataclass, field, fields


@dataclass
class No:
    linha: int = field(default=0, compare=False, kw_only=True)


@dataclass
class Programa(No):
    nome: str
    declaracoes: list["Declaracao"]
    comandos: list["Comando"]


@dataclass
class Declaracao(No):
    nome: str
    tipo: str  # "INTEIRO" ou "LOGICO"


class Comando(No):
    pass


@dataclass
class Atribuicao(Comando):
    alvo: str
    valor: "Expressao"


@dataclass
class Condicional(Comando):
    condicao: "Expressao"
    entao: list[Comando]
    senao: list[Comando]  # vazio quando não há INDEFERIDO


@dataclass
class Repeticao(Comando):
    condicao: "Expressao"
    corpo: list[Comando]


@dataclass
class Saida(Comando):
    valor: "Expressao | Texto"


@dataclass
class Entrada(Comando):
    alvo: str


class Expressao(No):
    pass


@dataclass
class Binaria(Expressao):
    op: str  # + - * / = <> < <= > >=
    esq: Expressao
    dir: Expressao


@dataclass
class Negacao(Expressao):
    valor: Expressao


@dataclass
class Numero(Expressao):
    valor: int


@dataclass
class Logico(Expressao):
    valor: bool


@dataclass
class Variavel(Expressao):
    nome: str


@dataclass
class Texto(No):
    valor: str


def serializar(no) -> str:
    """Texto canônico da árvore, sem números de linha. Duas árvores são
    iguais se e somente se as serializações são iguais."""
    if isinstance(no, list):
        return "[" + ",".join(serializar(x) for x in no) + "]"
    if isinstance(no, No):
        partes = [serializar(getattr(no, f.name)) for f in fields(no) if f.name != "linha"]
        return f"{type(no).__name__}(" + ",".join(partes) + ")"
    return repr(no)
