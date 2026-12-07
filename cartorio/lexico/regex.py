"""Expressões regulares -> AFN pela construção de Thompson (Unidade 2).

Um AFN é uma lista de transições (origem, rótulo, destino), em que o
rótulo é um Conjunto de caracteres ou None (transição vazia, ε).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ..carimbometro import carimbar


@dataclass(frozen=True)
class Conjunto:
    """Conjunto de caracteres. Com `negado`, é tudo menos `chars`."""
    chars: frozenset
    negado: bool = False

    def contem(self, simbolo: str, outro: str) -> bool:
        if simbolo == outro:  # "qualquer caractere fora do alfabeto explícito"
            return self.negado
        return (simbolo in self.chars) != self.negado


@dataclass
class AFN:
    n_estados: int = 0
    transicoes: list = field(default_factory=list)  # (origem, Conjunto | None, destino)
    aceitacao: dict = field(default_factory=dict)  # estado -> (prioridade, classe)

    def novo_estado(self) -> int:
        self.n_estados += 1
        return self.n_estados - 1

    def ligar(self, origem: int, rotulo: Conjunto | None, destino: int) -> None:
        carimbar()
        self.transicoes.append((origem, rotulo, destino))


_ESCAPES = {"n": "\n", "t": "\t", "r": "\r"}
_ESPECIAIS = set("|*+?()[]\\")


class _LeitorRegex:
    """Analisador descendente recursivo da sintaxe das expressões regulares:

        alt    = concat { "|" concat }
        concat = rep { rep }
        rep    = atomo { "*" | "+" | "?" }
        atomo  = "(" alt ")" | "[" classe "]" | "\\" c | c
    """

    def __init__(self, texto: str, afn: AFN):
        self.texto, self.i, self.afn = texto, 0, afn

    def espiar(self) -> str | None:
        return self.texto[self.i] if self.i < len(self.texto) else None

    def comer(self) -> str:
        carimbar()
        c = self.texto[self.i]
        self.i += 1
        return c

    # Cada função devolve um fragmento (inicio, fim) de Thompson.
    def alt(self):
        frags = [self.concat()]
        while self.espiar() == "|":
            self.comer()
            frags.append(self.concat())
        if len(frags) == 1:
            return frags[0]
        ini, fim = self.afn.novo_estado(), self.afn.novo_estado()
        for a, b in frags:
            self.afn.ligar(ini, None, a)
            self.afn.ligar(b, None, fim)
        return ini, fim

    def concat(self):
        frag = self.rep()
        while self.espiar() not in (None, "|", ")"):
            prox = self.rep()
            self.afn.ligar(frag[1], None, prox[0])
            frag = (frag[0], prox[1])
        return frag

    def rep(self):
        a, b = self.atomo()
        while self.espiar() in ("*", "+", "?"):
            op = self.comer()
            ini, fim = self.afn.novo_estado(), self.afn.novo_estado()
            self.afn.ligar(ini, None, a)
            self.afn.ligar(b, None, fim)
            if op in "*?":
                self.afn.ligar(ini, None, fim)
            if op in "*+":
                self.afn.ligar(b, None, a)
            a, b = ini, fim
        return a, b

    def atomo(self):
        c = self.comer()
        if c == "(":
            frag = self.alt()
            assert self.comer() == ")", "parêntese não fechado na expressão regular"
            return frag
        if c == "[":
            return self._fragmento(self.classe())
        if c == "\\":
            e = self.comer()
            return self._fragmento(Conjunto(frozenset({_ESCAPES.get(e, e)})))
        assert c not in _ESPECIAIS, f"caractere especial solto: {c!r}"
        return self._fragmento(Conjunto(frozenset({c})))

    def classe(self) -> Conjunto:
        negado = self.espiar() == "^"
        if negado:
            self.comer()
        chars = set()
        while self.espiar() != "]":
            c = self.comer()
            if c == "\\":
                c = _ESCAPES.get(self.comer(), self.texto[self.i - 1])
            if self.espiar() == "-" and self.i + 1 < len(self.texto) and self.texto[self.i + 1] != "]":
                self.comer()
                ate = self.comer()
                chars.update(chr(x) for x in range(ord(c), ord(ate) + 1))
            else:
                chars.add(c)
        self.comer()
        return Conjunto(frozenset(chars), negado)

    def _fragmento(self, conjunto: Conjunto):
        ini, fim = self.afn.novo_estado(), self.afn.novo_estado()
        self.afn.ligar(ini, conjunto, fim)
        return ini, fim


def thompson(especificacao: list[tuple[str, str]]) -> tuple[AFN, int]:
    """Um AFN para todas as classes: um estado inicial com transição vazia
    para o AFN de cada expressão. Devolve (afn, estado_inicial)."""
    afn = AFN()
    inicio = afn.novo_estado()
    for prioridade, (classe, expressao) in enumerate(especificacao):
        leitor = _LeitorRegex(expressao, afn)
        a, b = leitor.alt()
        assert leitor.i == len(expressao), f"sobrou texto na expressão de {classe}"
        afn.ligar(inicio, None, a)
        afn.aceitacao[b] = (prioridade, classe)
    return afn, inicio
