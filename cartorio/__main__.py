"""Linha de comando:

    python -m cartorio programa.buro [--burocracia N] [--eficiente]
                                     [--pericia-stf] [--mostrar-codigo]
"""
from __future__ import annotations

import argparse
import sys

from . import (carimbometro, fe_publica, intermediario, lexico, maquina_cartorio,
               protocolo, semantico, sintatico)
from .config import Config
from .erros import ErroCartorio, VariosErros


def compilar(fonte: str, config: Config, caminho: str | None = None, checksum_original: int = 0,
             ao_gerar=None) -> list:
    """Fonte -> código da Máquina de Cartório, passando por todas as fases."""
    def autenticar():
        protocolo.conferir_autenticidade(caminho, checksum_original, config)

    sufixo = " (revisão)" if config.revisao else ""
    with carimbometro.fase("1 léxico" + sufixo):
        autenticar()
        tokens = lexico.analisar(fonte, config)
    with carimbometro.fase("2 sintático" + sufixo):
        autenticar()
        arvore = sintatico.analisar(tokens, config)
    with carimbometro.fase("3 semântico" + sufixo):
        autenticar()
        semantico.verificar(arvore, fonte, config)
    with carimbometro.fase("4 intermediário" + sufixo):
        autenticar()
        tac = intermediario.gerar(arvore, config)
    with carimbometro.fase("5 geração" + sufixo):
        autenticar()
        codigo = maquina_cartorio.gerar(tac, config)
    if ao_gerar:
        ao_gerar(tac, codigo)
    if config.piora(4) and not config.revisao:
        with carimbometro.fase("7 fé pública"):
            fe_publica.conferir(arvore, codigo, config, compilar)
    return codigo


def compilar_e_executar(caminho: str, config: Config, ler=input, escrever=print, ao_gerar=None) -> None:
    with carimbometro.fase("0 protocolo"):
        fonte = protocolo.protocolar(caminho, config)
        original = protocolo.checksum(fonte)
    codigo = compilar(fonte, config, caminho, original, ao_gerar)
    with carimbometro.fase("6 execução"):
        maquina_cartorio.executar(codigo, config, ler, escrever)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="cartorio", description="O pior compilador do mundo.")
    p.add_argument("programa")
    p.add_argument("--burocracia", type=int, default=3, choices=range(1, 6))
    p.add_argument("--eficiente", action="store_true", help="desliga todas as pioras")
    p.add_argument("--pericia-stf", action="store_true", help="confirma a sintaxe com CYK")
    p.add_argument("--mostrar-codigo", action="store_true",
                   help="imprime o código intermediário e o da máquina antes de executar")
    p.add_argument("--sem-carimbometro", action="store_true", help="não imprime o relatório de custos")
    args = p.parse_args(argv)
    config = Config(args.burocracia, args.eficiente, args.pericia_stf)

    def mostrar(tac, codigo):
        if not args.mostrar_codigo:
            return
        print("== Código de três endereços ==", file=sys.stderr)
        for i in tac:
            print(f"  {i}", file=sys.stderr)
        print("== Código da Máquina de Cartório ==", file=sys.stderr)
        for i in codigo:
            print(f"  {i}", file=sys.stderr)
        print(file=sys.stderr)

    carimbometro.zerar()
    codigo_saida = 0
    try:
        compilar_e_executar(args.programa, config, ao_gerar=mostrar)
        veredito = "DEFERIDO"
    except VariosErros as e:
        for erro in e.erros:
            print(erro, file=sys.stderr)
        veredito, codigo_saida = "INDEFERIDO", 1
    except ErroCartorio as e:
        print(e, file=sys.stderr)
        veredito, codigo_saida = "INDEFERIDO", 1
    if not args.sem_carimbometro:
        modo = "eficiente" if args.eficiente else f"burocracia {args.burocracia}"
        print(f"\nPROCESSO {args.programa} ({modo}): {veredito}", file=sys.stderr)
        print(carimbometro.relatorio(), file=sys.stderr)
    return codigo_saida


if __name__ == "__main__":
    sys.exit(main())
