"""Tradução dirigida pela sintaxe: árvore de derivação -> árvore abstrata.

Cada não terminal tem uma regra que sintetiza o atributo `ast` a partir dos
filhos. Há um tradutor por gramática, porque a do LL(1) é fatorada e sem
recursão à esquerda (Soma -> Termo SomaLinha) e a do SLR é recursiva à
esquerda (Soma -> Soma '+' Termo). As duas precisam chegar à mesma árvore
abstrata: soma e produto associativos à esquerda.
"""
from __future__ import annotations

from .. import arvore as A
from ..carimbometro import carimbar
from .cst import NoDerivacao


def _linha(no: NoDerivacao) -> int:
    t = no.primeiro_token()
    return t.linha if t else 0


def _fator(no: NoDerivacao) -> A.Expressao:
    """Comum às duas gramáticas: Fator é igual nelas."""
    carimbar()
    f = no.filhos
    t = f[0].token
    if f[0].simbolo == "NUMERO":
        return A.Numero(int(t.lexema), linha=t.linha)
    if f[0].simbolo == "IDENT":
        return A.Variavel(t.lexema, linha=t.linha)
    if f[0].simbolo in ("VERDADE", "MENTIRA"):
        return A.Logico(f[0].simbolo == "VERDADE", linha=t.linha)
    if f[0].simbolo == "NAO":
        return A.Negacao(_fator(f[1]), linha=t.linha)
    return _expressao_generica(f[1])  # '(' Expressao ')'


_tradutor_expressao = {}


def _expressao_generica(no: NoDerivacao) -> A.Expressao:
    return _tradutor_expressao["atual"](no)


# ---------------------------------------------------------------- LL(1)

def _ll1_cauda(base: A.Expressao, cauda: NoDerivacao, operando) -> A.Expressao:
    """SomaLinha -> '+' Termo SomaLinha | ε : o atributo herdado `base` desce
    pela cauda e a árvore sai associativa à esquerda."""
    while cauda.filhos:
        carimbar()
        op, operando_no, cauda = cauda.filhos
        base = A.Binaria(op.token.lexema, base, operando(operando_no), linha=op.token.linha)
    return base


def _ll1_termo(no):
    return _ll1_cauda(_fator(no.filhos[0]), no.filhos[1], _fator)


def _ll1_soma(no):
    return _ll1_cauda(_ll1_termo(no.filhos[0]), no.filhos[1], _ll1_termo)


def _ll1_expressao(no):
    esq = _ll1_soma(no.filhos[0])
    rel = no.filhos[1]
    if not rel.filhos:
        return esq
    op = rel.filhos[0].filhos[0].token
    return A.Binaria(op.lexema, esq, _ll1_soma(rel.filhos[1]), linha=op.linha)


def _ll1_lista(no: NoDerivacao, item) -> list:
    """Declaracoes -> Declaracao Declaracoes | ε (idem Comandos)."""
    resultado = []
    while no.filhos:
        resultado.append(item(no.filhos[0]))
        no = no.filhos[1]
    return resultado


def _ll1_comando(no):
    c = no.filhos[0]
    f = c.filhos
    linha = _linha(c)
    if c.simbolo == "Atribuicao":
        return A.Atribuicao(f[0].token.lexema, _ll1_expressao(f[2]), linha=linha)
    if c.simbolo == "Condicional":
        senao = _ll1_lista(f[4].filhos[1], _ll1_comando) if f[4].filhos else []
        return A.Condicional(_ll1_expressao(f[1]), _ll1_lista(f[3], _ll1_comando), senao, linha=linha)
    if c.simbolo == "Repeticao":
        return A.Repeticao(_ll1_expressao(f[1]), _ll1_lista(f[3], _ll1_comando), linha=linha)
    if c.simbolo == "Saida":
        pub = f[1].filhos[0]
        valor = A.Texto(pub.token.lexema[1:-1], linha=linha) if pub.simbolo == "TEXTO" else _ll1_expressao(pub)
        return A.Saida(valor, linha=linha)
    return A.Entrada(f[1].token.lexema, linha=linha)


def _declaracao(no):
    f = no.filhos
    return A.Declaracao(f[1].token.lexema, f[3].filhos[0].simbolo, linha=_linha(no))


def de_ll1(raiz: NoDerivacao) -> A.Programa:
    _tradutor_expressao["atual"] = _ll1_expressao
    f = raiz.filhos
    return A.Programa(f[1].token.lexema, _ll1_lista(f[2], _declaracao), _ll1_lista(f[3], _ll1_comando),
                      linha=_linha(raiz))


# ---------------------------------------------------------------- SLR

def _slr_binaria(no, operando):
    """Soma -> Soma '+' Termo | Termo (idem Termo com Fator)."""
    carimbar()
    if len(no.filhos) == 1:
        return operando(no.filhos[0])
    esq, op, dir_ = no.filhos
    return A.Binaria(op.token.lexema, _slr_binaria(esq, operando), operando(dir_), linha=op.token.linha)


def _slr_termo(no):
    return _slr_binaria(no, _fator)


def _slr_soma(no):
    return _slr_binaria(no, _slr_termo)


def _slr_expressao(no):
    f = no.filhos
    if len(f) == 1:
        return _slr_soma(f[0])
    op = f[1].filhos[0].token
    return A.Binaria(op.lexema, _slr_soma(f[0]), _slr_soma(f[2]), linha=op.linha)


def _slr_lista(no: NoDerivacao, item) -> list:
    """Comandos -> Comandos Comando | ε."""
    resultado = []
    while no.filhos:
        resultado.append(item(no.filhos[1]))
        no = no.filhos[0]
    return resultado[::-1]


def _slr_comando(no):
    c = no.filhos[0]
    f = c.filhos
    linha = _linha(c)
    if c.simbolo == "Atribuicao":
        return A.Atribuicao(f[0].token.lexema, _slr_expressao(f[2]), linha=linha)
    if c.simbolo == "Condicional":
        senao = _slr_lista(f[5], _slr_comando) if len(f) == 8 else []
        return A.Condicional(_slr_expressao(f[1]), _slr_lista(f[3], _slr_comando), senao, linha=linha)
    if c.simbolo == "Repeticao":
        return A.Repeticao(_slr_expressao(f[1]), _slr_lista(f[3], _slr_comando), linha=linha)
    if c.simbolo == "Saida":
        valor = A.Texto(f[1].token.lexema[1:-1], linha=linha) if f[1].simbolo == "TEXTO" else _slr_expressao(f[1])
        return A.Saida(valor, linha=linha)
    return A.Entrada(f[1].token.lexema, linha=linha)


def de_slr(raiz: NoDerivacao) -> A.Programa:
    _tradutor_expressao["atual"] = _slr_expressao
    f = raiz.filhos
    return A.Programa(f[1].token.lexema, _slr_lista(f[2], _declaracao), _slr_lista(f[3], _slr_comando),
                      linha=_linha(raiz))
