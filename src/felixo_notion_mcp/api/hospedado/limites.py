"""Quanto cada um pode usar do servidor.

shortcut: a contagem fica na memória deste processo; com mais de uma réplica, cada uma contaria a
sua, e o contador precisa ir para um lugar comum (Redis ou Postgres).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Hashable, Iterator
from contextlib import contextmanager
from time import monotonic


class Ritmo:
    """No máximo ``maximo`` usos por ``janela_s`` segundos, para cada chave."""

    def __init__(self, maximo: int, janela_s: int = 60) -> None:
        self.maximo = maximo
        self.janela_s = janela_s
        self._janela = -1
        self._usos: Counter[Hashable] = Counter()

    def permite(self, chave: Hashable, peso: int = 1) -> bool:
        """Conta o uso e diz se ainda cabe. ``peso`` é quantos usos este vale."""

        janela = int(monotonic() // self.janela_s)
        if janela != self._janela:
            # Janela nova, tabela nova: a memória não cresce com o número de chaves já vistas.
            self._janela = janela
            self._usos.clear()
        self._usos[chave] += peso
        return self._usos[chave] <= self.maximo


class Vagas:
    """Quantas chamadas correm ao mesmo tempo, por chave e no total."""

    def __init__(self, por_chave: int, total: int) -> None:
        self.por_chave = por_chave
        self.total = total
        self._ocupadas: Counter[Hashable] = Counter()

    @contextmanager
    def ocupar(self, chave: Hashable) -> Iterator[bool]:
        """Entrega ``False`` quando não há vaga. A vaga é devolvida ao sair."""

        if self._ocupadas[chave] >= self.por_chave or self._ocupadas.total() >= self.total:
            yield False
            return
        self._ocupadas[chave] += 1
        try:
            yield True
        finally:
            self._ocupadas[chave] -= 1
            if not self._ocupadas[chave]:
                del self._ocupadas[chave]
