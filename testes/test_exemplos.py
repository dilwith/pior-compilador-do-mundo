"""Bateria de testes sobre exemplos/.

Cada programa válido roda em dois modos, --eficiente e --burocracia 3, e as
duas saídas precisam ser iguais à saída esperada (teste diferencial).
Cada programa inválido precisa produzir um erro que começa com o texto do
arquivo .erro (classe e posição).

Rodar da raiz do repositório:  python -m unittest discover -s testes -v
"""
from __future__ import annotations

import pathlib
import sys
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from cartorio import carimbometro  # noqa: E402
from cartorio.__main__ import compilar_e_executar  # noqa: E402
from cartorio.config import Config  # noqa: E402
from cartorio.erros import ErroCartorio, VariosErros  # noqa: E402

EXEMPLOS = RAIZ / "exemplos"
MODOS = {"eficiente": Config(eficiente=True), "burocracia 3": Config(burocracia=3)}
# A burocracia máxima (com fé pública) é cara: roda só nestes programas.
MAXIMA = {"fatorial.buro", "precedencia.buro"}


def rodar(programa: pathlib.Path, entrada: list[str], config: Config) -> list[str]:
    fila = list(entrada)
    saida: list[str] = []
    carimbometro.zerar()
    compilar_e_executar(str(programa), config, ler=lambda: fila.pop(0), escrever=lambda s: saida.append(str(s)))
    return saida


class TestValidos(unittest.TestCase):
    def test_validos(self):
        for prog in sorted((EXEMPLOS / "validos").glob("*.buro")):
            entrada = prog.with_suffix(".entrada").read_text().split()
            esperada = prog.with_suffix(".saida").read_text().splitlines()
            modos = dict(MODOS)
            if prog.name in MAXIMA:
                modos["burocracia 5"] = Config(burocracia=5)
            for nome, config in modos.items():
                with self.subTest(programa=prog.name, modo=nome):
                    self.assertEqual(rodar(prog, entrada, config), esperada)


class TestInvalidos(unittest.TestCase):
    def test_invalidos(self):
        for prog in sorted((EXEMPLOS / "invalidos").glob("*.buro")):
            esperado = prog.with_suffix(".erro").read_text().strip()
            for nome, config in MODOS.items():
                with self.subTest(programa=prog.name, modo=nome):
                    try:
                        rodar(prog, [], config)
                    except VariosErros as e:
                        mensagem = str(e.erros[0])
                    except ErroCartorio as e:
                        mensagem = str(e)
                    else:
                        self.fail("o programa deveria ter sido INDEFERIDO")
                    self.assertTrue(mensagem.startswith(esperado), f"{mensagem!r} não começa com {esperado!r}")


if __name__ == "__main__":
    unittest.main()
