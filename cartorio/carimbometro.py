"""Carimbômetro: conta operações elementares por fase e mede o tempo.

Uso dentro de uma fase:

    from cartorio.carimbometro import carimbar, fase
    with fase("lexico"):
        ...
        carimbar()          # uma operação elementar (ex.: comparar 1 caractere)
        carimbar(10)        # dez operações

O que conta como "operação elementar" de cada fase precisa ser descrito no
relatório, para a contagem ser comparável entre o modo honesto e o
burocrático.
"""
from __future__ import annotations

import time
from collections import defaultdict
from contextlib import contextmanager

_carimbos: dict[str, int] = defaultdict(int)
_tempos: dict[str, float] = defaultdict(float)
_fase_atual: list[str] = ["fora de fase"]


def zerar() -> None:
    _carimbos.clear()
    _tempos.clear()
    _fase_atual[:] = ["fora de fase"]


def carimbar(quantidade: int = 1) -> None:
    _carimbos[_fase_atual[-1]] += quantidade


@contextmanager
def fase(nome: str):
    _fase_atual.append(nome)
    inicio = time.perf_counter()
    try:
        yield
    finally:
        _tempos[nome] += time.perf_counter() - inicio
        _fase_atual.pop()


def total() -> int:
    return sum(_carimbos.values())


def relatorio() -> str:
    linhas = ["Carimbômetro"]
    for nome in sorted(set(_carimbos) | set(_tempos)):
        linhas.append(
            f"  {nome:<22} {_carimbos.get(nome, 0):>14,} carimbos"
            f"  {_tempos.get(nome, 0.0):>9.3f} s".replace(",", ".")
        )
    linhas.append(f"  {'TOTAL':<22} {total():>14,} carimbos".replace(",", "."))
    return "\n".join(linhas)
