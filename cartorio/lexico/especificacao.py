"""Especificação léxica do Burocrês: uma expressão regular por classe.

A sintaxe das expressões é a nossa (lida por regex.py, sem usar o módulo
`re` do Python): concatenação, `|`, `*`, `+`, `?`, parênteses, classes
`[a-z_]` e `[^"\\n]`, e escapes com `\\`.

A ordem da lista é a prioridade em caso de empate (mesmo lexema aceito por
duas classes). No Burocrês não há empate: reservadas são maiúsculas e
identificadores são minúsculos.
"""
from ..tokens import RESERVADAS

DESCARTAR = ("ESPACO", "COMENTARIO")

ESPECIFICACAO: list[tuple[str, str]] = [
    ("COMENTARIO", r"OBS:[^\n]*"),
    ("RESERVADA", "|".join(sorted(RESERVADAS))),
    ("IDENT", r"[a-z_][a-z0-9_]*"),
    ("NUMERO", r"[0-9]+"),
    ("TEXTO", r'"[^"\n]*"'),
    ("OPERADOR", r"<>|<=|>=|\+|-|\*|/|=|<|>"),
    ("PONTUACAO", r";|\(|\)|\."),
    ("ESPACO", r"[ \t\r\n]+"),
]
