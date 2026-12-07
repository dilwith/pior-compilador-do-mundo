"""Árvore de derivação (concreta), produzida pelos analisadores LL(1) e SLR
antes da tradução para a árvore abstrata."""
from __future__ import annotations

from dataclasses import dataclass, field

from ..tokens import Token


@dataclass
class NoDerivacao:
    simbolo: str
    filhos: list["NoDerivacao"] = field(default_factory=list)
    token: Token | None = None  # só nas folhas (terminais)

    def primeiro_token(self) -> Token | None:
        if self.token is not None:
            return self.token
        for f in self.filhos:
            t = f.primeiro_token()
            if t is not None:
                return t
        return None
