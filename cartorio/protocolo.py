"""Fase 0, Protocolo: leitura do fonte.

Versão honesta: lê o arquivo uma vez e devolve o texto. O(n).

Pioras:
- Reconhecimento de firma (burocracia >= 1): para obter cada caractere,
  reabre e relê o arquivo inteiro. São n leituras de tamanho n: O(n²).
- Cópia autenticada (burocracia >= 2): `conferir_autenticidade` é chamada
  antes de cada fase, relê o arquivo e recalcula o checksum para garantir
  que ninguém adulterou o processo no meio do caminho. O(n · fases).
"""
from __future__ import annotations

from .carimbometro import carimbar
from .config import Config
from .erros import ErroInterno


def _ler(caminho: str) -> str:
    with open(caminho, encoding="utf-8") as arquivo:
        texto = arquivo.read()
    carimbar(len(texto))
    return texto


def protocolar(caminho: str, config: Config) -> str:
    """Devolve o texto do fonte."""
    if not config.piora(1):
        return _ler(caminho)
    tamanho = len(_ler(caminho))
    caracteres = []
    for i in range(tamanho):
        # Reconhecimento de firma: cada caractere exige uma leitura completa.
        caracteres.append(_ler(caminho)[i])
    return "".join(caracteres)


def checksum(texto: str) -> int:
    """Hash polinomial simples (base 31, módulo 2^32)."""
    h = 0
    for c in texto:
        h = (h * 31 + ord(c)) % (1 << 32)
    carimbar(len(texto))
    return h


def conferir_autenticidade(caminho: str | None, checksum_original: int, config: Config) -> None:
    """Relê o arquivo e lança ErroInterno se o checksum mudou."""
    if caminho is None or not config.piora(2):
        return
    if checksum(_ler(caminho)) != checksum_original:
        raise ErroInterno("o fonte foi alterado durante a tramitação do processo.")
