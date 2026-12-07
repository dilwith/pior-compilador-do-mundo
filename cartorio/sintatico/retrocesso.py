"""1ª instância: descendente recursivo com retrocesso (aula de 21/09).

Escrito à mão, sem tabela e sem memoização, tentando sempre primeiro a
alternativa mais longa:

    expressao -> soma op_rel soma | soma
    soma      -> termo op_soma soma | termo
    termo     -> fator op_mul termo | fator

Quando a alternativa longa falha (não aparece o operador), a curta analisa
tudo de novo do zero. Num fator entre parênteses, expressao analisa soma 2
vezes, cada soma analisa termo 2 vezes e cada termo analisa fator 2 vezes:
C(d) = 8 · C(d - 1), ou seja, Θ(8^d) para d níveis de parênteses.

As regras são recursivas à direita, então a árvore sai associativa à
direita; ela é remontada à esquerda antes do acórdão.
"""
from __future__ import annotations

from .. import arvore as A
from ..carimbometro import carimbar
from ..tokens import Token

OP_REL = {"=", "<>", "<", "<=", ">", ">="}
OP_SOMA = {"+", "-"}
OP_MUL = {"*", "/"}


class Rejeitado(Exception):
    pass


class AnalisadorRetrocesso:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens

    def casa(self, pos: int, terminal: str) -> int | None:
        carimbar()
        return pos + 1 if self.tokens[pos].terminal == terminal else None

    def analisar(self) -> A.Programa:
        r = self.programa(0)
        if r is None:
            raise Rejeitado()
        return r[0]

    # Cada função devolve (resultado, nova_posicao) ou None se falhar.
    def programa(self, p):
        inicio = self.tokens[p]
        if (p := self.casa(p, "PROCESSO")) is None:
            return None
        nome = self.tokens[p].lexema
        if (p := self.casa(p, "IDENT")) is None:
            return None
        declaracoes = []
        while (r := self.declaracao(p)) is not None:
            declaracoes.append(r[0])
            p = r[1]
        comandos, p = self.comandos(p)
        for t in ("ARQUIVESE", ".", "$"):
            if (p := self.casa(p, t)) is None:
                return None
        return A.Programa(nome, declaracoes, comandos, linha=inicio.linha), p

    def declaracao(self, p):
        t0 = self.tokens[p]
        if (p := self.casa(p, "DECLARO")) is None:
            return None
        nome = self.tokens[p].lexema
        if (p := self.casa(p, "IDENT")) is None or (p := self.casa(p, "COMO")) is None:
            return None
        tipo = self.tokens[p].terminal
        if tipo not in ("INTEIRO", "LOGICO"):
            return None
        if (p := self.casa(p + 1, ";")) is None:
            return None
        return A.Declaracao(nome, tipo, linha=t0.linha), p

    def comandos(self, p):
        lista = []
        while (r := self.comando(p)) is not None:
            lista.append(r[0])
            p = r[1]
        return lista, p

    def comando(self, p):
        for alternativa in (self.atribuicao, self.condicional, self.repeticao, self.saida, self.entrada):
            r = alternativa(p)
            if r is not None:
                return r
        return None

    def atribuicao(self, p):
        t0 = self.tokens[p]
        if (p := self.casa(p, "IDENT")) is None or (p := self.casa(p, "RECEBE")) is None:
            return None
        if (r := self.expressao(p)) is None or (p := self.casa(r[1], ";")) is None:
            return None
        return A.Atribuicao(t0.lexema, r[0], linha=t0.linha), p

    def condicional(self, p):
        t0 = self.tokens[p]
        # Alternativa longa primeiro: com INDEFERIDO.
        for com_senao in (True, False):
            q = self.casa(p, "SE")
            if q is None or (r := self.expressao(q)) is None or (q := self.casa(r[1], "DEFERIDO")) is None:
                return None
            entao, q = self.comandos(q)
            senao = []
            if com_senao:
                if (q := self.casa(q, "INDEFERIDO")) is None:
                    continue
                senao, q = self.comandos(q)
            if (q := self.casa(q, "FIMSE")) is None or (q := self.casa(q, ";")) is None:
                continue
            return A.Condicional(r[0], entao, senao, linha=t0.linha), q
        return None

    def repeticao(self, p):
        t0 = self.tokens[p]
        if (p := self.casa(p, "ENQUANTO")) is None or (r := self.expressao(p)) is None:
            return None
        if (p := self.casa(r[1], "TRAMITE")) is None:
            return None
        corpo, p = self.comandos(p)
        if (p := self.casa(p, "FIMENQUANTO")) is None or (p := self.casa(p, ";")) is None:
            return None
        return A.Repeticao(r[0], corpo, linha=t0.linha), p

    def saida(self, p):
        t0 = self.tokens[p]
        if (p := self.casa(p, "PUBLIQUE")) is None:
            return None
        if (r := self.expressao(p)) is not None:
            valor, q = r
        elif (q := self.casa(p, "TEXTO")) is not None:
            valor = A.Texto(self.tokens[p].lexema[1:-1], linha=t0.linha)
        else:
            return None
        if (q := self.casa(q, ";")) is None:
            return None
        return A.Saida(valor, linha=t0.linha), q

    def entrada(self, p):
        t0 = self.tokens[p]
        if (p := self.casa(p, "REQUEIRA")) is None:
            return None
        nome = self.tokens[p].lexema
        if (p := self.casa(p, "IDENT")) is None or (p := self.casa(p, ";")) is None:
            return None
        return A.Entrada(nome, linha=t0.linha), p

    # ---------------------------------------------------- expressões
    def _cadeia(self, p, operandos, ops, proximo):
        """X -> Y op X | Y, devolvendo a lista plana (operandos, operadores)."""
        # Alternativa longa: Y op X.
        r = proximo(p)
        if r is not None:
            op = self.tokens[r[1]]
            carimbar()
            if op.terminal in ops:
                resto = self._cadeia(r[1] + 1, operandos, ops, proximo)
                if resto is not None:
                    (itens, operadores), q = resto
                    return ([r[0]] + itens, [op] + operadores), q
        # Alternativa curta: Y, analisado de novo do zero.
        r = proximo(p)
        if r is None:
            return None
        return ([r[0]], []), r[1]

    @staticmethod
    def _dobrar_a_esquerda(itens, operadores):
        resultado = itens[0]
        for op, item in zip(operadores, itens[1:]):
            resultado = A.Binaria(op.lexema, resultado, item, linha=op.linha)
        return resultado

    def _binaria(self, p, ops, proximo):
        r = self._cadeia(p, None, ops, proximo)
        if r is None:
            return None
        (itens, operadores), q = r
        return self._dobrar_a_esquerda(itens, operadores), q

    def expressao(self, p):
        # Alternativa longa: soma op_rel soma.
        r = self.soma(p)
        if r is not None and self.tokens[r[1]].terminal in OP_REL:
            op = self.tokens[r[1]]
            r2 = self.soma(r[1] + 1)
            if r2 is not None:
                return A.Binaria(op.lexema, r[0], r2[0], linha=op.linha), r2[1]
        # Alternativa curta: soma, analisada de novo do zero.
        return self.soma(p)

    def soma(self, p):
        return self._binaria(p, OP_SOMA, self.termo)

    def termo(self, p):
        return self._binaria(p, OP_MUL, self.fator)

    def fator(self, p):
        t = self.tokens[p]
        carimbar()
        if t.terminal == "NUMERO":
            return A.Numero(int(t.lexema), linha=t.linha), p + 1
        if t.terminal == "IDENT":
            return A.Variavel(t.lexema, linha=t.linha), p + 1
        if t.terminal in ("VERDADE", "MENTIRA"):
            return A.Logico(t.terminal == "VERDADE", linha=t.linha), p + 1
        if t.terminal == "NAO":
            r = self.fator(p + 1)
            return None if r is None else (A.Negacao(r[0], linha=t.linha), r[1])
        if t.terminal == "(":
            r = self.expressao(p + 1)
            if r is None or (q := self.casa(r[1], ")")) is None:
                return None
            return r[0], q
        return None
