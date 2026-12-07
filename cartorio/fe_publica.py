"""Piora "Fé pública" (burocracia >= 4).

O programa é reescrito em Burocrês a partir da árvore abstrata (um
"desanalisador"), compilado de novo do zero por todas as fases, e o código
da máquina das duas compilações precisa ser idêntico. A revisão da revisão
é dispensada mediante carimbo (Config.revisao), para não entrar em
recursão infinita. Dobra o custo de todas as fases.

Além da piada, isso testa de verdade que o analisador e o desanalisador são
inversos um do outro.
"""
from __future__ import annotations

from dataclasses import replace

from . import arvore as A
from .carimbometro import carimbar
from .config import Config
from .erros import ErroInterno


def _expr(e: A.Expressao) -> str:
    carimbar()
    if isinstance(e, A.Numero):
        return str(e.valor)
    if isinstance(e, A.Logico):
        return "VERDADE" if e.valor else "MENTIRA"
    if isinstance(e, A.Variavel):
        return e.nome
    if isinstance(e, A.Negacao):
        return f"NAO {_expr(e.valor)}"  # binárias já saem entre parênteses
    return f"({_expr(e.esq)} {e.op} {_expr(e.dir)})"


def _comandos(lista: list[A.Comando], nivel: int) -> list[str]:
    linhas = []
    pad = "  " * nivel
    for c in lista:
        if isinstance(c, A.Atribuicao):
            linhas.append(f"{pad}{c.alvo} RECEBE {_expr(c.valor)};")
        elif isinstance(c, A.Condicional):
            linhas.append(f"{pad}SE {_expr(c.condicao)} DEFERIDO")
            linhas += _comandos(c.entao, nivel + 1)
            if c.senao:
                linhas.append(f"{pad}INDEFERIDO")
                linhas += _comandos(c.senao, nivel + 1)
            linhas.append(f"{pad}FIMSE;")
        elif isinstance(c, A.Repeticao):
            linhas.append(f"{pad}ENQUANTO {_expr(c.condicao)} TRAMITE")
            linhas += _comandos(c.corpo, nivel + 1)
            linhas.append(f"{pad}FIMENQUANTO;")
        elif isinstance(c, A.Saida):
            valor = f'"{c.valor.valor}"' if isinstance(c.valor, A.Texto) else _expr(c.valor)
            linhas.append(f"{pad}PUBLIQUE {valor};")
        elif isinstance(c, A.Entrada):
            linhas.append(f"{pad}REQUEIRA {c.alvo};")
    return linhas


def desanalisar(p: A.Programa) -> str:
    linhas = [f"PROCESSO {p.nome}"]
    linhas += [f"  DECLARO {d.nome} COMO {d.tipo};" for d in p.declaracoes]
    linhas += _comandos(p.comandos, 1)
    linhas.append("ARQUIVESE.")
    return "\n".join(linhas) + "\n"


def conferir(programa: A.Programa, codigo: list, config: Config, compilar) -> None:
    fonte_revisada = desanalisar(programa)
    codigo_revisado = compilar(fonte_revisada, replace(config, revisao=True))
    original = [(i.op, i.arg) for i in codigo]
    revisado = [(i.op, i.arg) for i in codigo_revisado]
    if original != revisado:
        raise ErroInterno("a fé pública não reconheceu o código: a recompilação deu outro resultado.")
