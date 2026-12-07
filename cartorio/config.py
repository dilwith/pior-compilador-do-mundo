"""Configuração global de uma execução do compilador."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    # 1 = burocracia leve, 5 = burocracia máxima. Cada piora diz em que
    # nível começa a valer (veja o comentário no topo de cada módulo).
    burocracia: int = 3
    # Modo honesto: todas as pioras desligadas. Serve de oráculo para os
    # testes diferenciais e de linha de base para o Carimbômetro.
    eficiente: bool = False
    # Liga a perícia do STF (CYK), que é opcional.
    pericia_stf: bool = False
    # True durante a recompilação da fé pública, para que a revisão não
    # peça revisão da revisão (recursão infinita).
    revisao: bool = False

    def piora(self, nivel_minimo: int = 1) -> bool:
        """True se uma piora que começa em `nivel_minimo` deve rodar."""
        return not self.eficiente and self.burocracia >= nivel_minimo
