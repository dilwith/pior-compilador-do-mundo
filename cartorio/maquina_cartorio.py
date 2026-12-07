"""Fase 5, Geração de código e Máquina de Cartório (máquina de pilha).

Cada instrução de três endereços vira uma sequência para a pilha. Conjunto
de instruções:

    EMPILHA k | CARREGA x | GUARDA x
    SOMA | SUBTRAI | MULTIPLICA | DIVIDE | NEGA
    IGUAL | DIFERENTE | MENOR | MENOR_IGUAL | MAIOR | MAIOR_IGUAL
    ROTULO L | SALTA L | SALTA_SE_FALSO L
    LE x | ESCREVE | ESCREVE_TEXTO "..." | CONFERE | PARA

Versão honesta: inteiros do Python, memória num dicionário, rótulos
resolvidos uma vez. O(passos).

Pioras:
- Inteiros de Peano (burocracia >= 1): ver peano.py.
- Memória em via única (burocracia >= 1): lista de pares (nome, valor) com
  busca linear, copiada inteira a cada escrita. O(V) por acesso.
- Rótulo procurado a cada salto (burocracia >= 1): busca linear no código.
- Revalidação a cada passo (burocracia >= 2): antes de cada instrução, o
  programa inteiro é revalidado (instruções conhecidas, rótulos
  existentes). O(passos) vira O(passos · P).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .carimbometro import carimbar
from .config import Config
from .erros import ErroExecucao, ErroInterno
from .intermediario import OPERACOES, Instrucao
from .peano import Inteiro

OP_PILHA = {"+": "SOMA", "-": "SUBTRAI", "*": "MULTIPLICA", "/": "DIVIDE",
            "=": "IGUAL", "<>": "DIFERENTE", "<": "MENOR", "<=": "MENOR_IGUAL",
            ">": "MAIOR", ">=": "MAIOR_IGUAL"}
CONHECIDAS = set(OP_PILHA.values()) | {"EMPILHA", "CARREGA", "GUARDA", "NEGA", "ROTULO", "SALTA",
                                       "SALTA_SE_FALSO", "LE", "ESCREVE", "ESCREVE_TEXTO", "CONFERE", "PARA"}
SALTOS = {"SALTA", "SALTA_SE_FALSO"}


@dataclass(frozen=True)
class InstrucaoPilha:
    op: str
    arg: object = None
    linha: int = 0  # linha do fonte, para erros de execução

    def __str__(self) -> str:
        return self.op if self.arg is None else f"{self.op} {self.arg!r}"


def gerar(tac: list[Instrucao], config: Config) -> list[InstrucaoPilha]:
    codigo: list[InstrucaoPilha] = []

    def e(op, arg=None, linha=0):
        carimbar()
        codigo.append(InstrucaoPilha(op, arg, linha))

    for i in tac:
        ln = i.linha
        if i.op == "const":
            e("EMPILHA", i.b, ln)
            e("GUARDA", i.a, ln)
        elif i.op == "copia":
            e("CARREGA", i.b, ln)
            e("GUARDA", i.a, ln)
        elif i.op in OPERACOES:
            e("CARREGA", i.b, ln)
            e("CARREGA", i.c, ln)
            e(OP_PILHA[i.op], None, ln)
            e("GUARDA", i.a, ln)
        elif i.op == "nao":
            e("CARREGA", i.b, ln)
            e("NEGA", None, ln)
            e("GUARDA", i.a, ln)
        elif i.op == "rotulo":
            e("ROTULO", i.a, ln)
        elif i.op == "vai":
            e("SALTA", i.a, ln)
        elif i.op == "se_nao":
            e("CARREGA", i.b, ln)
            e("SALTA_SE_FALSO", i.a, ln)
        elif i.op == "le":
            e("LE", i.a, ln)
        elif i.op == "escreve":
            e("CARREGA", i.a, ln)
            e("ESCREVE", None, ln)
        elif i.op == "escreve_texto":
            e("ESCREVE_TEXTO", i.a, ln)
        elif i.op == "audita":
            e("CARREGA", i.c, ln)
            e("CARREGA", i.d, ln)
            e(OP_PILHA[i.b], None, ln)
            e("CARREGA", i.a, ln)
            e("CONFERE", None, ln)
        else:
            raise ErroInterno(f"instrução intermediária desconhecida: {i.op}")
    e("PARA")
    return codigo


def validar(codigo: list[InstrucaoPilha]) -> None:
    rotulos = set()
    for i in codigo:
        carimbar()
        if i.op not in CONHECIDAS:
            raise ErroInterno(f"instrução desconhecida na máquina: {i.op}")
        if i.op == "ROTULO":
            rotulos.add(i.arg)
    for i in codigo:
        carimbar()
        if i.op in SALTOS and i.arg not in rotulos:
            raise ErroInterno(f"salto para rótulo inexistente: {i.arg}")


class _Memoria:
    def __init__(self, config: Config):
        self.via_unica = config.piora(1)
        self.dict: dict = {}
        self.pares: list[tuple[str, object]] = []

    def ler(self, nome: str):
        carimbar()
        if not self.via_unica:
            return self.dict[nome]
        for n, v in self.pares:
            carimbar()
            if n == nome:
                return v
        raise ErroInterno(f"variável sem valor na memória: {nome}")

    def escrever(self, nome: str, valor) -> None:
        carimbar()
        if not self.via_unica:
            self.dict[nome] = valor
            return
        nova = [(n, v) for n, v in self.pares if n != nome]  # nova via do documento
        carimbar(len(self.pares))
        nova.append((nome, valor))
        self.pares = nova


def executar(codigo: list[InstrucaoPilha], config: Config,
             ler: Callable[[], str], escrever: Callable[[str], None]) -> None:
    """Executa o código. Lança ErroExecucao (ex.: divisão por zero)."""
    peano = config.piora(1)
    memoria = _Memoria(config)
    pilha: list = []
    validar(codigo)
    posicao_do_rotulo = {i.arg: k for k, i in enumerate(codigo) if i.op == "ROTULO"}

    def numero(n: int):
        return Inteiro.de_int(n) if peano else n

    def texto_de(valor) -> str:
        if isinstance(valor, bool):
            return "VERDADE" if valor else "MENTIRA"
        return str(valor.para_int() if peano else valor)

    def comparar(a, b) -> int:
        if isinstance(a, bool) or not peano:
            return (a > b) - (a < b)
        return a.compara(b)

    def saltar(rotulo) -> int:
        if not config.piora(1):
            return posicao_do_rotulo[rotulo]
        for k, i in enumerate(codigo):
            carimbar()
            if i.op == "ROTULO" and i.arg == rotulo:
                return k
        raise ErroInterno(f"rótulo {rotulo} sumiu do processo")

    pc = 0
    while True:
        if config.piora(2):
            validar(codigo)  # revalidação a cada passo
        i = codigo[pc]
        carimbar()
        pc += 1
        op = i.op
        if op == "EMPILHA":
            pilha.append(i.arg if isinstance(i.arg, bool) else numero(i.arg))
        elif op == "CARREGA":
            pilha.append(memoria.ler(i.arg))
        elif op == "GUARDA":
            memoria.escrever(i.arg, pilha.pop())
        elif op in ("SOMA", "SUBTRAI", "MULTIPLICA", "DIVIDE"):
            b, a = pilha.pop(), pilha.pop()
            if op == "SOMA":
                pilha.append(a + b)
            elif op == "SUBTRAI":
                pilha.append(a - b)
            elif op == "MULTIPLICA":
                pilha.append(a * b)
            else:
                try:
                    if peano:
                        pilha.append(a.dividir(b))
                    else:
                        if b == 0:
                            raise ZeroDivisionError
                        q = abs(a) // abs(b)
                        pilha.append(-q if (a < 0) != (b < 0) else q)
                except ZeroDivisionError:
                    raise ErroExecucao("divisão por zero indeferida.", i.linha) from None
        elif op in ("IGUAL", "DIFERENTE", "MENOR", "MENOR_IGUAL", "MAIOR", "MAIOR_IGUAL"):
            b, a = pilha.pop(), pilha.pop()
            c = comparar(a, b)
            pilha.append({"IGUAL": c == 0, "DIFERENTE": c != 0, "MENOR": c < 0,
                          "MENOR_IGUAL": c <= 0, "MAIOR": c > 0, "MAIOR_IGUAL": c >= 0}[op])
        elif op == "NEGA":
            pilha.append(not pilha.pop())
        elif op == "ROTULO":
            pass
        elif op == "SALTA":
            pc = saltar(i.arg)
        elif op == "SALTA_SE_FALSO":
            if not pilha.pop():
                pc = saltar(i.arg)
        elif op == "LE":
            bruto = ler().strip()
            sinal = bruto[1:] if bruto.startswith("-") else bruto
            if not sinal.isdigit():
                raise ErroExecucao(f"o requerimento '{bruto}' não é um número inteiro.", i.linha)
            memoria.escrever(i.arg, numero(int(bruto)))
        elif op == "ESCREVE":
            escrever(texto_de(pilha.pop()))
        elif op == "ESCREVE_TEXTO":
            escrever(i.arg)
        elif op == "CONFERE":
            calculado, refeito = pilha.pop(), pilha.pop()
            if comparar(calculado, refeito) != 0:
                raise ErroInterno("a auditoria encontrou uma conta que não fecha.", i.linha)
        elif op == "PARA":
            return
