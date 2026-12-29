"""Casos de uso de páginas de projeto no Notion."""

from __future__ import annotations

from dataclasses import dataclass

from felixo_notion_mcp import NotionClient
from felixo_notion_mcp.integrations.github import RepoInfo
from felixo_notion_mcp.services.sincronizar_github import CamposProjeto, _propriedades_pagina


@dataclass(frozen=True)
class ProjetoAtualizado:
    """Referência pública de uma página de projeto atualizada."""

    id: str
    url: str | None = None


def atualizar_pagina_projeto(
    page_id: str,
    repo: RepoInfo,
    *,
    notion_client: NotionClient,
    campos: CamposProjeto | None = None,
) -> ProjetoAtualizado:
    """Atualiza uma página de projeto com metadados normalizados do GitHub."""

    pagina = notion_client.atualizar_pagina(
        page_id,
        _propriedades_pagina(repo, campos),
    )
    return ProjetoAtualizado(
        id=str(pagina.get("id") or page_id),
        url=str(pagina["url"]) if pagina.get("url") else None,
    )
