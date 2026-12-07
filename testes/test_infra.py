"""Testes da infraestrutura compartilhada (já implementada)."""
from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from cartorio import arvore, carimbometro  # noqa: E402
from cartorio.erros import ErroLexico  # noqa: E402
from cartorio.tokens import Classe, Token  # noqa: E402


class TestInfra(unittest.TestCase):
    def test_serializar_ignora_linha(self):
        a = arvore.Binaria("+", arvore.Numero(1, linha=1), arvore.Variavel("x", linha=1), linha=1)
        b = arvore.Binaria("+", arvore.Numero(1, linha=9), arvore.Variavel("x", linha=9), linha=9)
        self.assertEqual(arvore.serializar(a), arvore.serializar(b))
        self.assertEqual(arvore.serializar(a), "Binaria('+',Numero(1),Variavel('x'))")

    def test_mensagem_de_erro(self):
        e = ErroLexico("o caractere '@' não consta no alfabeto oficial.", 3, 14)
        self.assertTrue(str(e).startswith("Erro léxico (linha 3, coluna 14)"))

    def test_terminal_do_token(self):
        self.assertEqual(Token(Classe.IDENT, "n", 1, 1).terminal, "IDENT")
        self.assertEqual(Token(Classe.RESERVADA, "RECEBE", 1, 3).terminal, "RECEBE")

    def test_carimbometro(self):
        carimbometro.zerar()
        with carimbometro.fase("lexico"):
            carimbometro.carimbar(3)
        self.assertEqual(carimbometro.total(), 3)


if __name__ == "__main__":
    unittest.main()
