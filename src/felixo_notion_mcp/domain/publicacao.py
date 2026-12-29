"""Onde gravar, num database de artigos, que o post foi publicado.

As colunas são achadas pelo conteúdo, nunca pela posição. Sem certeza a resposta é ``None``: vale
mais avisar do que trocar o link de outra coisa ou mudar o status errado. Veio do Felixo Editor
(``statusDeVolta.ts``).
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from felixo_notion_mcp.domain.colunas_de_tarefa import (
    Propriedades,
    coluna_de_status,
    normalizar_nome,
)

#: Começa por "publicado": "Não publicado" e "A publicar" dizem o contrário.
_PUBLICADO = re.compile(r"[^a-z]*(publicad[oa]|published)\b")
_SO_PUBLICADO = re.compile(r"[^a-z]*(publicad[oa]|published)[^a-z]*")
_COLUNA_DA_PUBLICACAO = re.compile(r"\b(publicad|publicac|publish)")


def e_da_publicacao(coluna: str) -> bool:
    """O nome da coluna diz que ela é da publicação ("URL publicada")."""

    return _COLUNA_DA_PUBLICACAO.search(normalizar_nome(coluna)) is not None


def coluna_da_url(propriedades: Propriedades) -> str | None:
    """A coluna ``url`` com nome de publicação ou, sem nenhuma assim, a única do database."""

    colunas = [nome for nome, info in propriedades.items() if info.get("type") == "url"]
    candidatas = [nome for nome in colunas if e_da_publicacao(nome)] or colunas
    return candidatas[0] if len(candidatas) == 1 else None


def status_publicado(propriedades: Propriedades) -> tuple[str, str] | None:
    """Coluna e opção que significam "publicado"; entre várias colunas, vale a de status."""

    achadas = {
        nome: opcao
        for nome, info in propriedades.items()
        if info.get("type") in {"select", "status"} and (opcao := _opcao_publicado(info))
    }
    if len(achadas) > 1:
        de_status = coluna_de_status(propriedades)
        achadas = {nome: opcao for nome, opcao in achadas.items() if nome == de_status}
    return next(iter(achadas.items()), None)


def _opcao_publicado(info: Mapping[str, Any]) -> str | None:
    opcoes = [opcao["name"] for opcao in (info.get(info["type"]) or {}).get("options", [])]
    parecidas = [nome for nome in opcoes if _PUBLICADO.match(normalizar_nome(nome))]
    exatas = [nome for nome in parecidas if _SO_PUBLICADO.fullmatch(normalizar_nome(nome))]
    candidatas = exatas or parecidas
    return candidatas[0] if len(candidatas) == 1 else None
