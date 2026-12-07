"""Mede o Carimbômetro em programas de tamanho crescente, no modo eficiente
e em cada nível de burocracia, e grava relatorio/custos.csv.

Uso, da raiz do repositório:  python ferramentas/medir_custos.py

O programa de teste tem k atribuições `x RECEBE x + 1;` seguidas de
`PUBLIQUE x;`, então o tamanho do fonte cresce linearmente com k.
"""
from __future__ import annotations

import csv
import pathlib
import sys
import tempfile
import time

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from cartorio import carimbometro  # noqa: E402
from cartorio.__main__ import compilar_e_executar  # noqa: E402
from cartorio.config import Config  # noqa: E402
from cartorio.lexico.afd import afd_honesto  # noqa: E402

TAMANHOS = (1, 2, 4, 8, 16, 32)
MODOS = [("eficiente", Config(eficiente=True))] + [(f"burocracia {n}", Config(burocracia=n)) for n in (1, 2, 3, 4)]


def programa(k: int) -> str:
    corpo = "".join("  x RECEBE x + 1;\n" for _ in range(k))
    return f"PROCESSO crescente\n  DECLARO x COMO INTEIRO;\n{corpo}  PUBLIQUE x;\nARQUIVESE.\n"


def main() -> None:
    # O modo honesto constrói o AFD uma vez só e reaproveita. Essa construção
    # única (cerca de 69 mil carimbos) fica fora da medição.
    afd_honesto()
    linhas = []
    with tempfile.TemporaryDirectory() as pasta:
        for k in TAMANHOS:
            caminho = pathlib.Path(pasta) / f"crescente_{k}.buro"
            fonte = programa(k)
            caminho.write_text(fonte, encoding="utf-8")
            for nome, config in MODOS:
                carimbometro.zerar()
                saida = []
                inicio = time.perf_counter()
                compilar_e_executar(str(caminho), config, ler=lambda: "0", escrever=saida.append)
                segundos = time.perf_counter() - inicio
                assert saida == [str(k)], saida
                linhas.append({"atribuicoes": k, "caracteres": len(fonte), "modo": nome,
                               "carimbos": carimbometro.total(), "segundos": round(segundos, 3)})
                print(f"k={k:>3}  {nome:<13} {carimbometro.total():>13,} carimbos  {segundos:7.2f} s")
    destino = RAIZ / "relatorio" / "custos.csv"
    with destino.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    print(f"gravado em {destino.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
