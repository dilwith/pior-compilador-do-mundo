"""3ª instância: SLR (aulas de 09/11 a 19/11), gerado de gramatica_slr.bnf.

Coleção canônica de itens LR(0), tabelas ACTION e GOTO com FOLLOW para as
reduções. Um conflito na construção é relatado como erro da gramática.

Piora "SLR com amnésia" (burocracia >= 3): a coleção canônica e as tabelas
são reconstruídas a cada shift.
"""
from __future__ import annotations

from ..carimbometro import carimbar
from ..config import Config
from ..erros import ErroInterno, ErroSintatico
from ..tokens import Token
from .cst import NoDerivacao
from .gramatica import FIM, Gramatica, Producao, calcular_first, calcular_follow, carregar


def _fechamento(g: Gramatica, itens) -> frozenset:
    conjunto, pilha = set(itens), list(itens)
    while pilha:
        p, ponto = pilha.pop()
        corpo = g.producoes[p].corpo
        carimbar()
        if ponto < len(corpo) and corpo[ponto] in g.nao_terminais:
            for q, prod in enumerate(g.producoes):
                if prod.cabeca == corpo[ponto] and (q, 0) not in conjunto:
                    conjunto.add((q, 0))
                    pilha.append((q, 0))
    return frozenset(conjunto)


def _desvio(g: Gramatica, itens, x: str) -> frozenset:
    return _fechamento(g, [(p, d + 1) for p, d in itens
                           if d < len(g.producoes[p].corpo) and g.producoes[p].corpo[d] == x])


def construir_tabelas(g: Gramatica):
    """Devolve (action, goto). action[(estado, terminal)] é ('s', estado),
    ('r', producao) ou ('ok',)."""
    follow = calcular_follow(g, calcular_first(g))
    colecao = [_fechamento(g, [(0, 0)])]
    indice = {colecao[0]: 0}
    action, goto = {}, {}
    k = 0
    while k < len(colecao):
        itens = colecao[k]
        simbolos = sorted({g.producoes[p].corpo[d] for p, d in itens if d < len(g.producoes[p].corpo)})
        for x in simbolos:
            alvo = _desvio(g, itens, x)
            if alvo not in indice:
                indice[alvo] = len(colecao)
                colecao.append(alvo)
            if x in g.nao_terminais:
                goto[(k, x)] = indice[alvo]
            else:
                action[(k, x)] = ("s", indice[alvo])
        for p, d in itens:
            prod = g.producoes[p]
            if d < len(prod.corpo):
                continue
            if p == 0:
                action[(k, FIM)] = ("ok",)
                continue
            for t in follow[prod.cabeca]:
                if (k, t) in action and action[(k, t)] != ("r", p):
                    raise ErroInterno(f"a gramática não é SLR: conflito no estado {k} com '{t}'.")
                action[(k, t)] = ("r", p)
        k += 1
    return action, goto


def gramatica_aumentada() -> Gramatica:
    g = carregar("gramatica_slr.bnf")
    inicial = g.inicial + "'"
    return Gramatica([Producao(inicial, (g.inicial,))] + g.producoes, inicial,
                     g.nao_terminais | {inicial})


class AnalisadorSLR:
    def __init__(self, config: Config):
        self.config = config
        self.g = gramatica_aumentada()
        self.action, self.goto = construir_tabelas(self.g)

    def analisar(self, tokens: list[Token]) -> NoDerivacao:
        estados, nos = [0], []
        i = 0
        while True:
            token = tokens[i]
            carimbar()
            acao = self.action.get((estados[-1], token.terminal))
            if acao is None:
                lexema = "o fim do arquivo" if token.terminal == FIM else f"'{token.lexema}'"
                raise ErroSintatico(f"{lexema} não era esperado aqui. Processo devolvido para correção.",
                                    token.linha, token.coluna)
            if acao[0] == "s":
                estados.append(acao[1])
                nos.append(NoDerivacao(token.terminal, token=token))
                i += 1
                if self.config.piora(3):  # amnésia: esquece e reconstrói tudo
                    self.action, self.goto = construir_tabelas(self.g)
            elif acao[0] == "r":
                prod = self.g.producoes[acao[1]]
                n = len(prod.corpo)
                filhos = nos[len(nos) - n:] if n else []
                del estados[len(estados) - n:]
                del nos[len(nos) - n:]
                nos.append(NoDerivacao(prod.cabeca, filhos))
                estados.append(self.goto[(estados[-1], prod.cabeca)])
            else:
                return nos[0]
