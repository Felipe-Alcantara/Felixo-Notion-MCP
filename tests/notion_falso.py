"""O database do Notion como a API ``2025-09-03`` o responde, para os testes que simulam a rede.

O database traz o índice das fontes; as colunas e as linhas são da fonte.
"""

from __future__ import annotations

from typing import Any

import responses

from felixo_notion_mcp.core.constants import NOTION_BASE_URL


def fonte_de(database_id: str) -> str:
    """O ID da fonte única do database simulado."""

    return f"ds-{database_id}"


def url_das_linhas(database_id: str) -> str:
    """Onde se consultam as linhas do database simulado."""

    return f"{NOTION_BASE_URL}/data_sources/{fonte_de(database_id)}/query"


def simular_database(database_id: str, dados: dict[str, Any] | None = None) -> None:
    """Registra o database e a fonte dele. ``dados`` traz ``properties`` e o que mais houver."""

    dados = dict(dados or {})
    colunas = dados.pop("properties", {})
    responses.add(
        responses.GET,
        f"{NOTION_BASE_URL}/databases/{database_id}",
        json={
            "object": "database",
            "id": database_id,
            "data_sources": [{"id": fonte_de(database_id), "name": "Fonte"}],
            **dados,
        },
    )
    responses.add(
        responses.GET,
        f"{NOTION_BASE_URL}/data_sources/{fonte_de(database_id)}",
        json={
            "object": "data_source",
            "id": fonte_de(database_id),
            "title": dados.get("title", []),
            "properties": colunas,
        },
    )
