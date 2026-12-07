"""Fase 4, Código intermediário de três endereços.

Formato da instrução (a interface com a geração de código). Temporários
começam com %, para não colidir com nomes de variáveis do usuário:

    Instrucao("const", "%t1", 5)             %t1 = 5
    Instrucao("copia", "x", "%t1")           x = %t1
    Instrucao("+", "%t3", "%t1", "%t2")      %t3 = %t1 + %t2  (idem - * / = <> < <= > >=)
    Instrucao("nao", "%t2", "%t1")           %t2 = not %t1
    Instrucao("rotulo", "L1")                L1:
    Instrucao("vai", "L1")                   goto L1
    Instrucao("se_nao", "L2", "%t4")         if not %t4 goto L2
    Instrucao("le", "x")                     read x
    Instrucao("escreve", "%t5")              print %t5
    Instrucao("escreve_texto", "ok")         print "ok"
    Instrucao("audita", "%t3", "+", "%t1", "%t2")   aborta se %t3 != %t1 + %t2

Versão honesta: um temporário por nó, constantes como estão. O(N).

Pioras:
- Desdobramento de constantes (burocracia >= 1): o inverso do constant
  folding. O literal k vira 1 + 1 + ... + 1, com k instruções: o tamanho do
  código passa a depender do valor, não do texto.
- Cópias autenticadas (burocracia >= 1): todo resultado é copiado para um
  temporário novo antes de ser usado. 2× instruções.
- Auditoria (burocracia >= 2): depois de cada conta, uma instrução
  `audita` refaz a conta e aborta se der diferente. +1 instrução por conta.
- Parecer arquivado sem leitura (burocracia >= 3): monta blocos básicos,
  grafo de fluxo e análise de vivacidade (ponto fixo), e ignora tudo.
"""
from __future__ import annotations

from dataclasses import dataclass

from . import arvore as A
from .carimbometro import carimbar
from .config import Config

OPERACOES = {"+", "-", "*", "/", "=", "<>", "<", "<=", ">", ">="}


@dataclass(frozen=True)
class Instrucao:
    op: str
    a: object = None
    b: object = None
    c: object = None
    d: object = None
    # Linha do fonte que gerou a instrução, para erros de execução.
    linha: int = 0

    def __str__(self) -> str:
        if self.op == "const":
            return f"{self.a} = {self.b!r}"
        if self.op == "copia":
            return f"{self.a} = {self.b}"
        if self.op in OPERACOES:
            return f"{self.a} = {self.b} {self.op} {self.c}"
        if self.op == "nao":
            return f"{self.a} = NAO {self.b}"
        if self.op == "rotulo":
            return f"{self.a}:"
        if self.op == "vai":
            return f"goto {self.a}"
        if self.op == "se_nao":
            return f"if not {self.b} goto {self.a}"
        if self.op == "audita":
            return f"audita {self.a} == {self.c} {self.b} {self.d}"
        return f"{self.op} {self.a!r}"


class _Gerador:
    def __init__(self, config: Config):
        self.config = config
        self.codigo: list[Instrucao] = []
        self.n_temp = self.n_rotulo = 0

    def temp(self) -> str:
        self.n_temp += 1
        return f"%t{self.n_temp}"

    def rotulo(self) -> str:
        self.n_rotulo += 1
        return f"L{self.n_rotulo}"

    def emitir(self, *campos, linha: int) -> None:
        carimbar()
        self.codigo.append(Instrucao(*campos, linha=linha))

    def autenticar(self, t: str, linha: int) -> str:
        """Cópia autenticada: o resultado só é usado depois de copiado."""
        if not self.config.piora(1):
            return t
        copia = self.temp()
        self.emitir("copia", copia, t, linha=linha)
        return copia

    def constante(self, valor, linha: int) -> str:
        if isinstance(valor, bool) or not self.config.piora(1) or valor <= 1:
            t = self.temp()
            self.emitir("const", t, valor, linha=linha)
            return t
        # Desdobramento: k = 1 + 1 + ... + 1
        acumulado = self.temp()
        self.emitir("const", acumulado, 1, linha=linha)
        for _ in range(valor - 1):
            um, soma = self.temp(), self.temp()
            self.emitir("const", um, 1, linha=linha)
            self.emitir("+", soma, acumulado, um, linha=linha)
            acumulado = soma
        return acumulado

    def expressao(self, e: A.Expressao) -> str:
        if isinstance(e, A.Numero):
            return self.autenticar(self.constante(e.valor, e.linha), e.linha)
        if isinstance(e, A.Logico):
            return self.autenticar(self.constante(e.valor, e.linha), e.linha)
        if isinstance(e, A.Variavel):
            t = self.temp()
            self.emitir("copia", t, e.nome, linha=e.linha)
            return t
        if isinstance(e, A.Negacao):
            v = self.expressao(e.valor)
            t = self.temp()
            self.emitir("nao", t, v, linha=e.linha)
            return self.autenticar(t, e.linha)
        esq, dir_ = self.expressao(e.esq), self.expressao(e.dir)
        t = self.temp()
        self.emitir(e.op, t, esq, dir_, linha=e.linha)
        if self.config.piora(2):
            self.emitir("audita", t, e.op, esq, dir_, linha=e.linha)
        return self.autenticar(t, e.linha)

    def comandos(self, lista: list[A.Comando]) -> None:
        for c in lista:
            self.comando(c)

    def comando(self, c: A.Comando) -> None:
        if isinstance(c, A.Atribuicao):
            self.emitir("copia", c.alvo, self.expressao(c.valor), linha=c.linha)
        elif isinstance(c, A.Condicional):
            senao, fim = self.rotulo(), self.rotulo()
            self.emitir("se_nao", senao, self.expressao(c.condicao), linha=c.linha)
            self.comandos(c.entao)
            self.emitir("vai", fim, linha=c.linha)
            self.emitir("rotulo", senao, linha=c.linha)
            self.comandos(c.senao)
            self.emitir("rotulo", fim, linha=c.linha)
        elif isinstance(c, A.Repeticao):
            inicio, fim = self.rotulo(), self.rotulo()
            self.emitir("rotulo", inicio, linha=c.linha)
            self.emitir("se_nao", fim, self.expressao(c.condicao), linha=c.linha)
            self.comandos(c.corpo)
            self.emitir("vai", inicio, linha=c.linha)
            self.emitir("rotulo", fim, linha=c.linha)
        elif isinstance(c, A.Saida):
            if isinstance(c.valor, A.Texto):
                self.emitir("escreve_texto", c.valor.valor, linha=c.linha)
            else:
                self.emitir("escreve", self.expressao(c.valor), linha=c.linha)
        elif isinstance(c, A.Entrada):
            self.emitir("le", c.alvo, linha=c.linha)


def gerar(programa: A.Programa, config: Config) -> list[Instrucao]:
    g = _Gerador(config)
    for d in programa.declaracoes:  # variáveis começam com 0 ou MENTIRA
        g.emitir("const", d.nome, False if d.tipo == "LOGICO" else 0, linha=d.linha)
    g.comandos(programa.comandos)
    if config.piora(3):
        parecer_arquivado(g.codigo)
    return g.codigo


# ------------------------------------------------------------------ parecer

def _usa_e_define(i: Instrucao) -> tuple[set, set]:
    if i.op == "const":
        return set(), {i.a}
    if i.op in ("copia", "nao"):
        return {i.b}, {i.a}
    if i.op in OPERACOES:
        return {i.b, i.c}, {i.a}
    if i.op == "se_nao":
        return {i.b}, set()
    if i.op == "escreve":
        return {i.a}, set()
    if i.op == "le":
        return set(), {i.a}
    if i.op == "audita":
        return {i.a, i.c, i.d}, set()
    return set(), set()


def parecer_arquivado(codigo: list[Instrucao]) -> dict:
    """Blocos básicos, grafo de fluxo e vivacidade. O resultado é devolvido
    e ninguém lê: sabemos otimizar e escolhemos não fazer."""
    lideres = {0}
    for k, i in enumerate(codigo):
        carimbar()
        if i.op == "rotulo":
            lideres.add(k)
        if i.op in ("vai", "se_nao") and k + 1 < len(codigo):
            lideres.add(k + 1)
    inicios = sorted(lideres)
    blocos = [codigo[a:b] for a, b in zip(inicios, inicios[1:] + [len(codigo)])]
    bloco_do_rotulo = {b[0].a: n for n, b in enumerate(blocos) if b and b[0].op == "rotulo"}
    sucessores = []
    for n, b in enumerate(blocos):
        ultimo = b[-1]
        s = set()
        if ultimo.op in ("vai", "se_nao"):
            s.add(bloco_do_rotulo[ultimo.a])
        if ultimo.op != "vai" and n + 1 < len(blocos):
            s.add(n + 1)
        sucessores.append(s)
    usa, define = [], []
    for b in blocos:
        u, d = set(), set()
        for i in b:
            ui, di = _usa_e_define(i)
            u |= ui - d
            d |= di
        usa.append(u)
        define.append(d)
    vivas_entrada = [set() for _ in blocos]
    mudou = True
    while mudou:
        mudou = False
        for n in reversed(range(len(blocos))):
            carimbar(len(sucessores[n]) + 1)
            saida = set().union(*(vivas_entrada[s] for s in sucessores[n])) if sucessores[n] else set()
            entrada = usa[n] | (saida - define[n])
            if entrada != vivas_entrada[n]:
                vivas_entrada[n] = entrada
                mudou = True
    return {"blocos": len(blocos), "vivas": vivas_entrada}
