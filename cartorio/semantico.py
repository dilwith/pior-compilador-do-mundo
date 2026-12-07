"""Fase 3, Análise semântica.

Regras:
- variável declarada antes do uso; sem declaração duplicada;
- + - * / exigem INTEIRO dos dois lados e dão INTEIRO;
- < <= > >= exigem INTEIRO e dão LOGICO; = e <> exigem o mesmo tipo dos
  dois lados e dão LOGICO; NAO exige LOGICO;
- atribuição exige o tipo declarado; condição de SE e ENQUANTO exige
  LOGICO; REQUEIRA exige variável INTEIRO.
Variáveis começam valendo 0 (INTEIRO) ou MENTIRA (LOGICO).

O tipo é um atributo sintetizado de cada expressão (aula de 10/12).

Versão honesta: uma passada recursiva, O(N).

Pioras:
- Checagem de tipos em cascata (burocracia >= 1): em cada nó da expressão,
  o tipo da subárvore inteira é recalculado do zero, sem guardar o
  atributo. A soma dos tamanhos das subárvores é O(N · altura), O(N²) no
  pior caso.
- Grafo de dependências por varredura (burocracia >= 2): monta o grafo de
  dependências dos atributos `tipo` e faz a ordenação topológica
  avaliando um único atributo pronto por varredura completa. O(A²) em vez
  de O(A + E).
- Consulta ao arquivo morto (burocracia >= 3): para cada uso de variável,
  roda o léxico de novo, do início do fonte até a linha do uso, e confere
  que existe `DECLARO nome` antes. Usa o léxico honesto, senão nem o
  cartório aguenta.
"""
from __future__ import annotations

from . import arvore as A
from .carimbometro import carimbar
from .config import Config
from .erros import ErroInterno, ErroSemantico, VariosErros
from .tabela_simbolos import Simbolo, TabelaSimbolos

ARITMETICOS = {"+", "-", "*", "/"}
ORDEM = {"<", "<=", ">", ">="}
IGUALDADE = {"=", "<>"}


class _Verificador:
    def __init__(self, fonte: str, config: Config):
        self.fonte, self.config = fonte, config
        self.tabela = TabelaSimbolos(config)
        self.erros: list[ErroSemantico] = []

    def erro(self, mensagem: str, linha: int) -> None:
        self.erros.append(ErroSemantico(mensagem, linha))

    # ------------------------------------------------ tipo (sintetizado)
    def tipo(self, e: A.Expressao, relatar: bool = True) -> str | None:
        """Devolve INTEIRO, LOGICO ou None (erro já relatado)."""
        carimbar()
        if isinstance(e, A.Numero):
            return "INTEIRO"
        if isinstance(e, A.Logico):
            return "LOGICO"
        if isinstance(e, A.Variavel):
            s = self.consultar(e.nome, e.linha, relatar)
            return s.tipo if s else None
        if isinstance(e, A.Negacao):
            t = self.tipo(e.valor, relatar)
            if t not in (None, "LOGICO"):
                if relatar:
                    self.erro(f"NAO exige LOGICO e recebeu {t}.", e.linha)
                return None
            return None if t is None else "LOGICO"
        te, td = self.tipo(e.esq, relatar), self.tipo(e.dir, relatar)
        if te is None or td is None:
            return None
        if e.op in ARITMETICOS or e.op in ORDEM:
            if te != "INTEIRO" or td != "INTEIRO":
                if relatar:
                    self.erro(f"o operador '{e.op}' exige INTEIRO dos dois lados e recebeu {te} e {td}.", e.linha)
                return None
            return "INTEIRO" if e.op in ARITMETICOS else "LOGICO"
        if te != td:
            if relatar:
                self.erro(f"o operador '{e.op}' exige o mesmo tipo dos dois lados e recebeu {te} e {td}.", e.linha)
            return None
        return "LOGICO"

    def tipo_da_expressao(self, e: A.Expressao) -> str | None:
        t = self.tipo(e)
        if self.config.piora(1):
            self._cascata(e)
        if self.config.piora(2):
            if self._por_grafo(e) != t:
                raise ErroInterno("o grafo de dependências chegou a outro tipo.", e.linha)
        return t

    def _cascata(self, e: A.Expressao) -> None:
        """Recalcula do zero o tipo de cada subárvore (sem relatar de novo)."""
        for no in _nos(e):
            self.tipo(no, relatar=False)

    def _por_grafo(self, e: A.Expressao) -> str | None:
        """Ordenação topológica por varredura: em cada varredura completa,
        avalia só o primeiro atributo cujas dependências estão prontas."""
        nos = list(_nos(e))
        deps = {id(n): [id(f) for f in _filhos(n)] for n in nos}
        valor: dict[int, str | None] = {}
        while len(valor) < len(nos):
            for n in nos:
                carimbar()
                if id(n) not in valor and all(d in valor for d in deps[id(n)]):
                    valor[id(n)] = self._regra(n, [valor[d] for d in deps[id(n)]])
                    break
        return valor[id(e)]

    def _regra(self, n: A.Expressao, tipos_filhos: list) -> str | None:
        """A regra semântica de um nó, dados os atributos dos filhos."""
        if isinstance(n, A.Numero):
            return "INTEIRO"
        if isinstance(n, A.Logico):
            return "LOGICO"
        if isinstance(n, A.Variavel):
            s = self.tabela.buscar(n.nome)
            return s.tipo if s else None
        if None in tipos_filhos:
            return None
        if isinstance(n, A.Negacao):
            return "LOGICO" if tipos_filhos == ["LOGICO"] else None
        te, td = tipos_filhos
        if n.op in ARITMETICOS:
            return "INTEIRO" if te == td == "INTEIRO" else None
        if n.op in ORDEM:
            return "LOGICO" if te == td == "INTEIRO" else None
        return "LOGICO" if te == td else None

    # ------------------------------------------------ variáveis
    def consultar(self, nome: str, linha: int, relatar: bool = True) -> Simbolo | None:
        s = self.tabela.buscar(nome)
        if s is None:
            if relatar:
                self.erro(f"'{nome}' não possui cadastro. Declare antes de usar.", linha)
            return None
        if relatar and self.config.piora(3):
            self._arquivo_morto(nome, linha)
        return s

    def _arquivo_morto(self, nome: str, linha: int) -> None:
        from .lexico import analisar  # import tardio: o léxico também importa daqui
        tokens = analisar(self.fonte, Config(eficiente=True))
        for a, b in zip(tokens, tokens[1:]):
            carimbar()
            if a.linha > linha:
                break
            if a.lexema == "DECLARO" and b.lexema == nome:
                return
        raise ErroInterno(f"o arquivo morto não encontrou a declaração de '{nome}'.", linha)

    # ------------------------------------------------ comandos
    def programa(self, p: A.Programa) -> None:
        for d in p.declaracoes:
            try:
                self.tabela.inserir(Simbolo(d.nome, d.tipo, d.linha))
            except ErroSemantico as e:
                self.erros.append(e)
        self.comandos(p.comandos)

    def comandos(self, lista: list[A.Comando]) -> None:
        for c in lista:
            self.comando(c)

    def exigir(self, e: A.Expressao, esperado: str, contexto: str, linha: int) -> None:
        t = self.tipo_da_expressao(e)
        if t is not None and t != esperado:
            self.erro(f"{contexto} exige {esperado} e recebeu {t}.", linha)

    def comando(self, c: A.Comando) -> None:
        if isinstance(c, A.Atribuicao):
            s = self.consultar(c.alvo, c.linha)
            t = self.tipo_da_expressao(c.valor)
            if s and t and s.tipo != t:
                self.erro(f"'{c.alvo}' é {s.tipo} e não pode receber {t}.", c.linha)
        elif isinstance(c, A.Condicional):
            self.exigir(c.condicao, "LOGICO", "a condição", c.linha)
            self.comandos(c.entao)
            self.comandos(c.senao)
        elif isinstance(c, A.Repeticao):
            self.exigir(c.condicao, "LOGICO", "a condição", c.linha)
            self.comandos(c.corpo)
        elif isinstance(c, A.Saida):
            if not isinstance(c.valor, A.Texto):
                self.tipo_da_expressao(c.valor)
        elif isinstance(c, A.Entrada):
            s = self.consultar(c.alvo, c.linha)
            if s and s.tipo != "INTEIRO":
                self.erro(f"REQUEIRA só aceita INTEIRO, e '{c.alvo}' é {s.tipo}.", c.linha)


def _filhos(e: A.Expressao) -> list[A.Expressao]:
    if isinstance(e, A.Binaria):
        return [e.esq, e.dir]
    if isinstance(e, A.Negacao):
        return [e.valor]
    return []


def _nos(e: A.Expressao):
    yield e
    for f in _filhos(e):
        yield from _nos(f)


def verificar(programa: A.Programa, fonte: str, config: Config) -> None:
    """Lança VariosErros com todos os erros semânticos, em ordem de linha."""
    v = _Verificador(fonte, config)
    v.programa(programa)
    if v.erros:
        raise VariosErros(sorted(v.erros, key=lambda e: e.linha or 0))
