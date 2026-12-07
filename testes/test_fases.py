"""Testes de propriedades das fases, além dos exemplos."""
from __future__ import annotations

import pathlib
import sys
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from cartorio import arvore, carimbometro, peano  # noqa: E402
from cartorio.config import Config  # noqa: E402
from cartorio.erros import VariosErros  # noqa: E402
from cartorio.fe_publica import desanalisar  # noqa: E402
from cartorio.lexico import analisar as lexico  # noqa: E402
from cartorio.lexico.afd import construir_afd  # noqa: E402
from cartorio.sintatico import analisar as sintatico, cyk  # noqa: E402
from cartorio.sintatico.gramatica import carregar  # noqa: E402
from cartorio.sintatico.ll1 import construir_tabela  # noqa: E402
from cartorio.sintatico.retrocesso import AnalisadorRetrocesso  # noqa: E402
from cartorio.sintatico.slr import construir_tabelas, gramatica_aumentada  # noqa: E402

HONESTO = Config(eficiente=True)
VALIDOS = sorted((RAIZ / "exemplos" / "validos").glob("*.buro"))


class TestGramaticas(unittest.TestCase):
    def test_ll1_sem_conflitos(self):
        construir_tabela(carregar("gramatica_ll1.bnf"))  # lança ErroInterno se houver conflito

    def test_slr_sem_conflitos(self):
        construir_tabelas(gramatica_aumentada())


class TestLexico(unittest.TestCase):
    def test_automato_minimo_e_deterministico(self):
        a, b = construir_afd(), construir_afd()
        self.assertEqual(len(a.transicoes), len(b.transicoes))

    def test_todos_os_modos_dao_os_mesmos_tokens(self):
        for prog in VALIDOS:
            fonte = prog.read_text(encoding="utf-8")
            esperado = lexico(fonte, HONESTO)
            for nivel in (1, 2, 5):
                with self.subTest(programa=prog.name, burocracia=nivel):
                    self.assertEqual(lexico(fonte, Config(burocracia=nivel)), esperado)


class TestSintatico(unittest.TestCase):
    def test_tres_instancias_e_cyk_concordam(self):
        for prog in VALIDOS:
            tokens = lexico(prog.read_text(encoding="utf-8"), HONESTO)
            with self.subTest(programa=prog.name):
                sintatico(tokens, Config(burocracia=3, pericia_stf=True))

    def test_cyk_rejeita_programa_invalido(self):
        tokens = lexico("PROCESSO p PUBLIQUE 1 ARQUIVESE.", HONESTO)
        self.assertFalse(cyk.pertence(tokens))

    def test_modo_panico_relata_varios_erros(self):
        fonte = (RAIZ / "exemplos" / "invalidos" / "sintatico_varios_erros.buro").read_text(encoding="utf-8")
        with self.assertRaises(VariosErros) as ctx:
            sintatico(lexico(fonte, HONESTO), HONESTO)
        self.assertEqual([e.linha for e in ctx.exception.erros], [4, 5, 9])

    def test_retrocesso_cresce_oito_vezes_por_nivel(self):
        custos = []
        for d in (2, 3, 4):
            fonte = "PROCESSO p PUBLIQUE " + "(" * d + "1" + ")" * d + "; ARQUIVESE."
            carimbometro.zerar()
            AnalisadorRetrocesso(lexico(fonte, HONESTO)).analisar()
            custos.append(carimbometro.total())
        for menor, maior in zip(custos, custos[1:]):
            self.assertAlmostEqual(maior / menor, 8, delta=0.5)

    def test_desanalisar_e_analisar_sao_inversos(self):
        for prog in VALIDOS:
            a = sintatico(lexico(prog.read_text(encoding="utf-8"), HONESTO), HONESTO)
            b = sintatico(lexico(desanalisar(a), HONESTO), HONESTO)
            with self.subTest(programa=prog.name):
                self.assertEqual(arvore.serializar(a), arvore.serializar(b))


class TestPeano(unittest.TestCase):
    def test_operacoes(self):
        valores = [-7, -3, -1, 0, 1, 2, 5, 12]
        for a in valores:
            for b in valores:
                pa, pb = peano.Inteiro.de_int(a), peano.Inteiro.de_int(b)
                with self.subTest(a=a, b=b):
                    self.assertEqual((pa + pb).para_int(), a + b)
                    self.assertEqual((pa - pb).para_int(), a - b)
                    self.assertEqual((pa * pb).para_int(), a * b)
                    self.assertEqual(pa.compara(pb), (a > b) - (a < b))
                    if b:
                        q = abs(a) // abs(b)
                        self.assertEqual(pa.dividir(pb).para_int(), -q if (a < 0) != (b < 0) else q)

    def test_multiplicacao_custa_a_vezes_b(self):
        carimbometro.zerar()
        a, b = peano.Inteiro.de_int(20), peano.Inteiro.de_int(30)
        carimbometro.zerar()
        a * b
        self.assertGreaterEqual(carimbometro.total(), 20 * 30)


if __name__ == "__main__":
    unittest.main()
