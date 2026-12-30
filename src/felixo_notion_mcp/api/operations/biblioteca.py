"""Operações da biblioteca: coletar, traduzir, gerar PDF, capas e importar artigos."""

from __future__ import annotations

from typing import Any

from felixo_notion_mcp.api.operations.entrada import (
    markdown_obrigatorio,
    texto_obrigatorio,
    texto_opcional,
)
from felixo_notion_mcp.api.operations.registro import Contexto, Efeito, operacao


@operacao(Efeito.LEITURA, cli="coletar-artigos", antigo="notion.discover_articles")
def coletar_artigos(
    contexto: Contexto, site: str, usar_pagina_inicial: bool = True
) -> dict[str, Any]:
    """Lista os artigos de um site (feed, sitemap e links da página inicial). Leitura."""

    from felixo_notion_mcp.services import coleta

    achado = coleta.descobrir_artigos(
        texto_obrigatorio(site, "site"), usar_pagina_inicial=usar_pagina_inicial
    )
    return {
        "site": achado.site,
        "fontes": achado.fontes,
        "artigos": [vars(item) for item in achado.artigos],
    }


@operacao(Efeito.LEITURA, cli="artigo-markdown", antigo="notion.extract_article")
def artigo_markdown(contexto: Contexto, url: str) -> dict[str, Any]:
    """Baixa uma página e extrai título, data, texto, links, imagens e markdown. Leitura.

    ``markdown`` traz só o miolo, com as imagens no lugar e o bloco de metadados que a
    ``artigo_pdf`` lê.
    """

    from felixo_notion_mcp.services import coleta

    return vars(coleta.coletar_artigo(texto_obrigatorio(url, "url")))


@operacao(Efeito.LEITURA, cli="traduzir", antigo="notion.translate_markdown")
def traduzir(
    contexto: Contexto, texto: str, idioma: str = "português do Brasil", modelo: str | None = None
) -> dict[str, str]:
    """Traduz um Markdown pelo OpenRouter, deixando blocos de código intactos."""

    from felixo_notion_mcp.integrations.openrouter import ProvedorOpenRouter
    from felixo_notion_mcp.services import traducao

    return {
        "texto": traducao.traduzir_markdown(
            markdown_obrigatorio(texto, "texto"),
            provedor=ProvedorOpenRouter(),
            idioma=idioma,
            modelo=texto_opcional(modelo),
        )
    }


@operacao(Efeito.CRIACAO, cli="artigo-pdf", antigo="notion.article_to_pdf")
def artigo_pdf(
    contexto: Contexto,
    caminho_markdown: str,
    saida_pdf: str,
    url_original: str,
    autor: str,
    licenca: str | None = None,
    pasta_cache_imagens: str | None = None,
) -> dict[str, Any]:
    """Gera o PDF de um Markdown com metadados (Edge/Chrome headless). Cria arquivo local."""

    from pathlib import Path

    from felixo_notion_mcp.integrations import pdf

    saida = pdf.gerar_pdf(
        Path(texto_obrigatorio(caminho_markdown, "caminho_markdown")).read_text(
            encoding="utf-8"
        ),
        Path(texto_obrigatorio(saida_pdf, "saida_pdf")),
        url_original=url_original,
        autor=autor,
        licenca=texto_opcional(licenca),
        cache_imagens=Path(pasta_cache_imagens) if pasta_cache_imagens else None,
    )
    return {"pdf": str(saida), "bytes": saida.stat().st_size}


@operacao(Efeito.CRIACAO, cli="gerar-capa", antigo="notion.generate_cover")
def gerar_capa(
    contexto: Contexto, titulo: str, subtitulo: str, saida_png: str, estilo: str = "claro"
) -> dict[str, Any]:
    """Desenha uma capa 1500x600 original (tipografia e formas abstratas). Cria arquivo local."""

    from pathlib import Path

    from felixo_notion_mcp.integrations import imagens

    saida = imagens.gerar_capa(titulo, subtitulo, Path(saida_png), estilo=estilo)
    return {"capa": str(saida), "bytes": saida.stat().st_size}


@operacao(Efeito.CRIACAO, cli="importar-artigos", antigo="notion.import_articles")
def importar_artigos(
    contexto: Contexto,
    pasta_rascunhos: str,
    database_id: str,
    opcoes_livres: list[str] | None = None,
    nao_completar: list[str] | None = None,
    dry_run: bool = True,
) -> dict[str, Any]:
    """Grava rascunhos (``<chave>.json``/``.md``) numa biblioteca sem duplicar nem apagar.

    ``<chave>.sinopse.md``, opcional, abre o corpo da linha nova; ``sem_sinopse`` lista as que
    ficaram sem.

    Ferramenta de escrita — requer confirmação. ``dry_run`` (padrão) só mostra o plano.
    """

    from pathlib import Path

    from felixo_notion_mcp.services import biblioteca

    return biblioteca.importar_artigos(
        biblioteca.carregar_rascunhos(
            Path(texto_obrigatorio(pasta_rascunhos, "pasta_rascunhos"))
        ),
        texto_obrigatorio(database_id, "database_id"),
        cliente=contexto.cliente,
        opcoes_livres=opcoes_livres or [],
        nao_completar=biblioteca.ler_pares(nao_completar or [], "nao_completar"),
        dry_run=dry_run,
    )
