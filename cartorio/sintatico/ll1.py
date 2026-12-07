"""2ª instância: LL(1) preditivo tabular (aulas de 24/09 a 01/10), gerado
de gramatica_ll1.bnf.

Recuperação de erros em modo pânico (aula de 03/12): quando o não terminal
do topo não tem entrada para o token, descartamos tokens até achar um do
FOLLOW (desempilha o não terminal) ou do FIRST (tenta de novo). Quando o
terminal do topo não casa, relatamos e o desempilhamos, como se tivesse
sido inserido. Assim vários erros são relatados numa execução só.

Um não terminal anulável sem entrada para o token usa a produção vazia,
para que o erro apareça no terminal esperado (ex.: "esperava ';'").

Piora "LL(1) que esquece a tabela" (burocracia >= 2): a cada consulta,
FIRST e FOLLOW são recalculados por ponto fixo e a entrada M[A, a] é
deduzida de novo. O(1) por token vira O(|G|²) por token.
"""
from __future__ import annotations

from ..carimbometro import carimbar
from ..config import Config
from ..erros import ErroInterno, ErroSintatico, VariosErros
from ..tokens import Token
from .cst import NoDerivacao
from .gramatica import (FIM, VAZIO, Gramatica, Producao, calcular_first,
                        calcular_follow, carregar, first_de_sequencia)

MAX_ERROS = 10


def construir_tabela(g: Gramatica) -> dict[tuple[str, str], Producao]:
    first = calcular_first(g)
    follow = calcular_follow(g, first)
    tabela: dict[tuple[str, str], Producao] = {}
    for p in g.producoes:
        f = first_de_sequencia(g, first, p.corpo)
        terminais = (f - {VAZIO}) | (follow[p.cabeca] if VAZIO in f else set())
        for t in terminais:
            if (p.cabeca, t) in tabela:
                raise ErroInterno(f"a gramática não é LL(1): conflito em M[{p.cabeca}, {t}].")
            tabela[(p.cabeca, t)] = p
    return tabela


def _entrada_esquecida(g: Gramatica, a: str, t: str) -> Producao | None:
    """A mesma entrada da tabela, deduzida do zero."""
    first = calcular_first(g)
    follow = calcular_follow(g, first)
    for p in g.de(a):
        f = first_de_sequencia(g, first, p.corpo)
        if t in f - {VAZIO} or (VAZIO in f and t in follow[a]):
            return p
    return None


def _descrever(token: Token) -> str:
    return "o fim do arquivo" if token.terminal == FIM else f"'{token.lexema}'"


class AnalisadorLL1:
    def __init__(self, config: Config):
        self.config = config
        self.g = carregar("gramatica_ll1.bnf")
        self.tabela = construir_tabela(self.g)
        self.first = calcular_first(self.g)
        self.follow = calcular_follow(self.g, self.first)
        self.anulaveis = {a for a in self.g.nao_terminais if VAZIO in self.first[a]}

    def entrada(self, a: str, t: str) -> Producao | None:
        carimbar()
        if self.config.piora(2):
            return _entrada_esquecida(self.g, a, t)
        return self.tabela.get((a, t))

    def analisar(self, tokens: list[Token]) -> NoDerivacao:
        raiz = NoDerivacao(self.g.inicial)
        pilha: list[NoDerivacao] = [NoDerivacao(FIM), raiz]
        erros: list[ErroSintatico] = []
        i = 0
        ultimo_erro = -1  # posição do último erro, para não relatar cascatas no mesmo token

        def relatar(mensagem: str, token: Token) -> None:
            nonlocal ultimo_erro
            if i != ultimo_erro:
                erros.append(ErroSintatico(mensagem, token.linha, token.coluna))
                ultimo_erro = i
        while pilha:
            topo, token = pilha[-1], tokens[i]
            t = token.terminal
            if self.g.eh_terminal(topo.simbolo):
                pilha.pop()
                if topo.simbolo == t:
                    topo.token = token
                    if t != FIM:
                        i += 1
                    continue
                relatar(f"esperava '{topo.simbolo}' e recebeu {_descrever(token)}. "
                        "Processo devolvido para correção.", token)
                if topo.simbolo == FIM:  # sobrou texto depois de ARQUIVESE.
                    break
            else:
                p = self.entrada(topo.simbolo, t)
                if p is None and topo.simbolo in self.anulaveis:
                    p = Producao(topo.simbolo, ())
                if p is not None:
                    pilha.pop()
                    topo.filhos = [NoDerivacao(s) for s in p.corpo]
                    pilha.extend(reversed(topo.filhos))
                    continue
                esperados = sorted(x for x in self.first[topo.simbolo] if x != VAZIO)
                relatar(f"recebeu {_descrever(token)} quando esperava um de: {', '.join(esperados)}. "
                        "Processo devolvido para correção.", token)
                # Modo pânico: descarta tokens até um de sincronização.
                while tokens[i].terminal not in self.follow[topo.simbolo] | self.first[topo.simbolo] \
                        and tokens[i].terminal != FIM:
                    i += 1
                if tokens[i].terminal not in self.first[topo.simbolo]:
                    pilha.pop()
            if len(erros) >= MAX_ERROS:
                break
        if erros:
            raise VariosErros(erros)
        return raiz
