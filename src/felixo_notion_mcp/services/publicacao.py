"""Levar um artigo do Notion para um blog e registrar no Notion que ele saiu.

Veio do Felixo Editor (``importacao.ts``, ``download.ts`` e ``statusDeVolta.ts``). O registro "qual
post veio de qual página" é estado do editor e continua nele.
"""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import quote, urlsplit

from felixo_notion_mcp import NotionClient
from felixo_notion_mcp.core.utils import chave_de_id
from felixo_notion_mcp.domain import properties as p
from felixo_notion_mcp.domain.content import blocos_para_markdown, imagens_dos_blocos
from felixo_notion_mcp.domain.publicacao import coluna_da_url, e_da_publicacao, status_publicado
from felixo_notion_mcp.domain.readers import ler_title, ler_url
from felixo_notion_mcp.integrations.downloads import baixar

AVISO_IMAGENS = (
    "As URLs das imagens guardadas no Notion expiram em cerca de 1 hora: "
    "baixe-as antes de publicar."
)


def importar_artigo(
    page_id: str, *, cliente: NotionClient, pasta_imagens: Path | None = None
) -> dict[str, Any]:
    """Lê uma página como artigo: título, Markdown para publicar e a lista de imagens.

    Args:
        page_id: Página do artigo.
        cliente: Cliente Notion.
        pasta_imagens: Baixa as imagens para esta pasta e aponta o Markdown para
            ``./<pasta>/notion-<página>-01.png``, relativo a um ``.md`` ao lado dela. O fim do ID
            da página entra no nome para dois artigos caberem na mesma pasta. Sem ela, o Markdown
            fica com as URLs do Notion, que expiram.

    Returns:
        ``id``, ``titulo``, ``markdown``, ``imagens`` (``url``, ``alt`` e, se baixada,
        ``arquivo``) e ``avisos``.

    Raises:
        DownloadErro: Uma imagem não pôde ser baixada.
    """

    pagina = cliente.obter_pagina(page_id)
    propriedades = (pagina.get("properties") or {}).values()
    titulo = ler_title(next((prop for prop in propriedades if prop.get("type") == "title"), None))
    blocos = cliente.ler_blocos(page_id, buscar_todos=True, recursivo=True)
    markdown = blocos_para_markdown(blocos, artigo=True)
    imagens = imagens_dos_blocos(blocos)
    if pasta_imagens is not None:
        prefixo = f"notion-{chave_de_id(page_id)[-12:]}"
        markdown = _baixar_imagens(markdown, imagens, Path(pasta_imagens), prefixo)
    return {
        "id": page_id,
        "titulo": titulo or "(sem título)",
        "markdown": markdown,
        "imagens": imagens,
        "avisos": [AVISO_IMAGENS] if imagens and pasta_imagens is None else [],
    }


def _baixar_imagens(
    markdown: str, imagens: list[dict[str, str]], pasta: Path, prefixo: str
) -> str:
    """Baixa cada imagem uma vez, anota ``arquivo`` nela e troca a URL no Markdown."""

    arquivos: dict[str, str] = {}
    for imagem in imagens:
        url = imagem["url"]
        if url not in arquivos:
            nome = f"{prefixo}-{len(arquivos) + 1:02d}{_extensao(url)}"
            baixar(url, pasta, nome=nome, usar_cache=False)
            arquivos[url] = f"./{quote(pasta.resolve().name)}/{nome}"
            markdown = markdown.replace(f"]({url})", f"]({arquivos[url]})")
        imagem["arquivo"] = arquivos[url]
    return markdown


def _extensao(url: str) -> str:
    sufixo = PurePosixPath(urlsplit(url).path).suffix
    return sufixo if re.fullmatch(r"\.[A-Za-z0-9]{1,5}", sufixo) else ".png"


def registrar_publicacao(page_id: str, url: str, *, cliente: NotionClient) -> dict[str, Any]:
    """Grava na linha do artigo a URL do post e o status "publicado".

    Nunca inventa coluna nem opção: o que não dá para achar com certeza não é gravado e vira um
    aviso. Repetir com a mesma URL deixa tudo igual.

    Args:
        page_id: Linha do artigo no database.
        url: Endereço do post publicado.
        cliente: Cliente Notion.

    Returns:
        ``id``, ``coluna_url`` e ``coluna_status`` (``None`` no que não foi gravado), ``status``
        (a opção gravada) e ``avisos``.

    Raises:
        ValueError: A URL não é ``http(s)`` ou a página não é linha de um database.
    """

    url = url.strip()
    if not url.startswith(("http://", "https://")):
        raise ValueError("A URL do post deve começar com http:// ou https://.")
    pagina = cliente.obter_pagina(page_id)
    database_id = (pagina.get("parent") or {}).get("database_id")
    if not database_id:
        raise ValueError(f"A página {page_id} não é linha de um database: não há onde registrar.")
    schema = cliente.get_database(database_id).get("properties") or {}

    gravar: dict[str, Any] = {}
    avisos: list[str] = []

    coluna_url = coluna_da_url(schema)
    atual = ler_url((pagina.get("properties") or {}).get(coluna_url)) if coluna_url else None
    if coluna_url is None:
        avisos.append("Nenhuma coluna de URL é com certeza a do post: a URL não foi gravada.")
    elif atual and atual != url and not e_da_publicacao(coluna_url):
        avisos.append(f"A coluna '{coluna_url}' já tem outro link: a URL não foi gravada.")
        coluna_url = None
    else:
        gravar[coluna_url] = p.url(url)

    coluna_status, opcao = status_publicado(schema) or (None, None)
    if coluna_status and opcao:
        tipo = schema[coluna_status]["type"]
        gravar[coluna_status] = p.select(opcao) if tipo == "select" else p.status(opcao)
    else:
        colunas = [f"'{n}'" for n, i in schema.items() if i.get("type") in {"select", "status"}]
        avisos.append(
            f"Nenhuma opção de {', '.join(colunas)} é com certeza a de publicado: "
            "o status não foi alterado."
            if colunas
            else "O database não tem coluna de status: o status não foi alterado."
        )

    if gravar:
        cliente.atualizar_pagina(page_id, gravar)
    return {
        "id": page_id,
        "coluna_url": coluna_url,
        "coluna_status": coluna_status,
        "status": opcao,
        "avisos": avisos,
    }
