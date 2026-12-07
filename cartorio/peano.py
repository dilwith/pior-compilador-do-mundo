"""Inteiros de Peano: números como cadeias de carimbos, S(S(S(Zero))).

Um natural é uma lista encadeada: Zero é None, e S(n) é um nó que aponta
para n. Um inteiro é um sinal mais um natural. Toda operação anda pela
cadeia, um carimbo por passo:

    soma          O(a + b)
    subtração     O(a + b)
    multiplicação O(a · b)
    divisão       O(a)        (subtrações sucessivas, trunca em direção a 0)
    comparação    O(min(a, b))

A representação unária tem tamanho igual ao valor, então o custo depende
do valor dos números, e não da quantidade de dígitos.
"""
from __future__ import annotations

from .carimbometro import carimbar


class S:
    __slots__ = ("anterior",)

    def __init__(self, anterior: "S | None"):
        self.anterior = anterior


def natural(n: int) -> S | None:
    r = None
    for _ in range(n):
        carimbar()
        r = S(r)
    return r


def para_int_natural(a: S | None) -> int:
    n = 0
    while a is not None:
        carimbar()
        n, a = n + 1, a.anterior
    return n


def _soma_nat(a, b):
    """Empilha um S sobre b para cada S de a."""
    while a is not None:
        carimbar()
        b, a = S(b), a.anterior
    return b


def _compara_nat(a, b) -> int:
    """-1, 0 ou 1. Anda nas duas cadeias ao mesmo tempo."""
    while a is not None and b is not None:
        carimbar()
        a, b = a.anterior, b.anterior
    if a is None and b is None:
        return 0
    return -1 if a is None else 1


def _sub_nat(a, b):
    """a - b, supondo a >= b: tira um S de cada até b acabar."""
    while b is not None:
        carimbar()
        a, b = a.anterior, b.anterior
    return a


def _mul_nat(a, b):
    r = None
    while a is not None:
        carimbar()
        r, a = _soma_nat(b, r), a.anterior
    return r


class Inteiro:
    """Sinal + natural de Peano. O zero é sempre não negativo."""
    __slots__ = ("negativo", "nat")

    def __init__(self, negativo: bool, nat: S | None):
        self.negativo = negativo and nat is not None
        self.nat = nat

    @staticmethod
    def de_int(n: int) -> "Inteiro":
        return Inteiro(n < 0, natural(abs(n)))

    def para_int(self) -> int:
        n = para_int_natural(self.nat)
        return -n if self.negativo else n

    def __neg__(self) -> "Inteiro":
        return Inteiro(not self.negativo, self.nat)

    def __add__(self, outro: "Inteiro") -> "Inteiro":
        if self.negativo == outro.negativo:
            return Inteiro(self.negativo, _soma_nat(self.nat, outro.nat))
        if _compara_nat(self.nat, outro.nat) >= 0:
            return Inteiro(self.negativo, _sub_nat(self.nat, outro.nat))
        return Inteiro(outro.negativo, _sub_nat(outro.nat, self.nat))

    def __sub__(self, outro: "Inteiro") -> "Inteiro":
        return self + (-outro)

    def __mul__(self, outro: "Inteiro") -> "Inteiro":
        return Inteiro(self.negativo != outro.negativo, _mul_nat(self.nat, outro.nat))

    def dividir(self, outro: "Inteiro") -> "Inteiro":
        if outro.nat is None:
            raise ZeroDivisionError
        quociente, resto = None, self.nat
        while _compara_nat(resto, outro.nat) >= 0:
            resto = _sub_nat(resto, outro.nat)
            quociente = S(quociente)
        return Inteiro(self.negativo != outro.negativo, quociente)

    def compara(self, outro: "Inteiro") -> int:
        if self.negativo != outro.negativo:
            return -1 if self.negativo else 1
        c = _compara_nat(self.nat, outro.nat)
        return -c if self.negativo else c
