"""Descobre as colunas de tarefa de um database que não usa os nomes padrão.

Olha só o nome e o tipo, que são os mesmos no schema do database e em cada página: a coluna lida
é sempre aquela em que se grava. Na dúvida não escolhe nenhuma, porque gravar o status na coluna
errada estraga dado. As palavras e a ordem de preferência vêm do Felixo AI Core
(``pickStatusPropertyName`` e ``pickDoneCheckboxName``, em ``notion-client.cjs``).
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping
from typing import Any

Propriedades = Mapping[str, Mapping[str, Any]]

_STATUS = re.compile(r"\b(status|etapa|estado|situacao|fase|stage)\b")
_CONCLUIDA = re.compile(r"\b(conclu|done|complet|feit|finaliz|finish)")
_PRAZO = re.compile(r"\b(prazo|vencimento|vence|entrega|limite|deadline|due)\b")
#: Colunas do tipo ``status`` que dizem outra coisa sobre a tarefa.
_NAO_E_STATUS = re.compile(r"\b(prior|urg|esforco|duracao|effort)")


def normalizar_nome(nome: str) -> str:
    """Nome de coluna ou opção para comparar: sem acento, emoji, ``_`` nem maiúscula."""

    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return sem_acento.replace("_", " ").casefold().strip()


def _do_tipo(propriedades: Propriedades, tipo: str) -> list[str]:
    return sorted(nome for nome, info in propriedades.items() if info.get("type") == tipo)


def _pelo_nome(propriedades: Propriedades, tipo: str, palavras: re.Pattern[str]) -> str | None:
    """Coluna do ``tipo`` com uma das ``palavras`` no nome; vence a que só tem a palavra."""

    nomes = [n for n in _do_tipo(propriedades, tipo) if palavras.search(normalizar_nome(n))]
    exatos = [n for n in nomes if palavras.fullmatch(normalizar_nome(n))]
    return next(iter(exatos or nomes), None)


def coluna_de_titulo(propriedades: Propriedades) -> str | None:
    """A coluna ``title``, que todo database tem."""

    return next(iter(_do_tipo(propriedades, "title")), None)


def coluna_de_status(propriedades: Propriedades, *, exceto: str | None = None) -> str | None:
    """A coluna que diz em que ponto a tarefa está.

    Na ordem: ``status`` com nome de status; ``select`` com nome de status; a única coluna do
    tipo ``status``; e, sem nenhuma delas, o checkbox de tarefa concluída.
    """

    candidatas = {nome: info for nome, info in propriedades.items() if nome != exceto}
    pelo_nome = _pelo_nome(candidatas, "status", _STATUS) or _pelo_nome(
        candidatas, "select", _STATUS
    )
    if pelo_nome:
        return pelo_nome
    sobras = [
        nome
        for nome in _do_tipo(candidatas, "status")
        if not _NAO_E_STATUS.search(normalizar_nome(nome))
    ]
    if len(sobras) == 1:
        return sobras[0]
    return _pelo_nome(candidatas, "checkbox", _CONCLUIDA)


def coluna_de_prazo(propriedades: Propriedades) -> str | None:
    """A coluna de data que o nome diz ser prazo; "Data" sozinha pode ser qualquer coisa."""

    return _pelo_nome(propriedades, "date", _PRAZO)
