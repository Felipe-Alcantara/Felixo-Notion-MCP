"""Operações da biblioteca: coletar, traduzir, gerar PDF, capas e importar artigos."""

from __future__ import annotations

from typing import Any, Literal

from felixo_notion_mcp.api.operations.entrada import (
    markdown_obrigatorio,
    texto_obrigatorio,
    texto_opcional,
)
from felixo_notion_mcp.api.operations.registro import (
    Contexto,
    Disponibilidade,
    Efeito,
    operacao,
)


@operacao(
    Efeito.LEITURA, cli="coletar-artigos", antigo="notion.discover_articles",
    disponibilidade=Disponibilidade.LOCAL,
)
def coletar_artigos(
    contexto: Contexto, site: str, usar_pagina_inicial: bool = True, extrair: bool = False
) -> dict[str, Any]:
    """Lista os artigos de um site (feed, sitemap e links da página inicial). Leitura.

    ``extrair`` baixa também cada artigo, com texto, markdown e contagem de palavras: a resposta
    fica grande, então prefira ``artigo_markdown`` num artigo só.
    """

    from felixo_notion_mcp.services import coleta

    achado = coleta.descobrir_artigos(
        texto_obrigatorio(site, "site"), usar_pagina_inicial=usar_pagina_inicial
    )
    artigos = [vars(item) for item in achado.artigos]
    if extrair:
        artigos = [vars(coleta.coletar_artigo(artigo["url"])) for artigo in artigos]
        artigos = [{**artigo, "palavras": len(artigo["texto"].split())} for artigo in artigos]
    return {
        "site": achado.site,
        "fontes": achado.fontes,
        "total": len(artigos),
        "artigos": artigos,
    }


@operacao(
    Efeito.LEITURA, cli="artigo-markdown", antigo="notion.extract_article",
    disponibilidade=Disponibilidade.LOCAL,
)
def artigo_markdown(contexto: Contexto, url: str) -> dict[str, Any]:
    """Baixa uma página e extrai título, data, texto, links, imagens e markdown. Leitura.

    ``markdown`` traz só o miolo, com as imagens no lugar e o bloco de metadados que a
    ``artigo_pdf`` lê.
    """

    from felixo_notion_mcp.services import coleta

    return vars(coleta.coletar_artigo(texto_obrigatorio(url, "url")))


@operacao(
    Efeito.LEITURA, cli="traduzir", antigo="notion.translate_markdown",
    disponibilidade=Disponibilidade.LOCAL,
)
def traduzir(
    contexto: Contexto,
    texto: str,
    idioma: str = "português do Brasil",
    modelo: str | None = None,
    provedor: Literal["openrouter", "codex"] = "openrouter",
    titulo: str | None = None,
) -> dict[str, str]:
    """Traduz um Markdown por IA, com blocos de código e metadados intactos.

    Args:
        texto: O Markdown a traduzir.
        idioma: Idioma de destino.
        modelo: Modelo do provedor (sem isto, o padrão dele).
        provedor: ``openrouter`` usa a ``OPENROUTER_API_KEY``; ``codex`` GASTA A COTA da conta
            do ChatGPT logada no Codex CLI da máquina.
        titulo: Título já traduzido, para texto com bloco de metadados; o de origem fica em
            ``titulo_original``.
    """

    from felixo_notion_mcp.integrations.codex_cli import ProvedorCodexCLI
    from felixo_notion_mcp.integrations.openrouter import ProvedorOpenRouter
    from felixo_notion_mcp.services import traducao

    return {
        "texto": traducao.traduzir_artigo(
            markdown_obrigatorio(texto, "texto"),
            provedor=ProvedorCodexCLI() if provedor == "codex" else ProvedorOpenRouter(),
            titulo=texto_opcional(titulo),
            idioma=idioma,
            modelo=texto_opcional(modelo),
        )
    }


@operacao(
    Efeito.CRIACAO, cli="artigo-pdf", antigo="notion.article_to_pdf",
    disponibilidade=Disponibilidade.LOCAL,
)
def artigo_pdf(
    contexto: Contexto,
    caminho_markdown: str,
    saida_pdf: str,
    url_original: str,
    autor: str,
    licenca: str | None = None,
    pasta_cache_imagens: str | None = None,
    titular: str | None = None,
    largura_imagens: int = 1400,
    qualidade_imagens: int = 82,
    tempo_limite_s: int = 300,
) -> dict[str, Any]:
    """Gera o PDF de um Markdown com metadados (Edge/Chrome headless). Cria arquivo local.

    ``licenca`` é um aviso opcional no rodapé ("MIT", "CC BY 4.0"), e ``titular``, o dono dos
    direitos. Com ``pasta_cache_imagens``, as imagens são reduzidas a ``largura_imagens`` e
    ``qualidade_imagens`` antes de entrar.
    """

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
        titular=texto_opcional(titular),
        cache_imagens=Path(pasta_cache_imagens) if pasta_cache_imagens else None,
        largura_imagens=largura_imagens,
        qualidade_imagens=qualidade_imagens,
        tempo_limite_s=tempo_limite_s,
    )
    return {"pdf": str(saida), "bytes": saida.stat().st_size}


@operacao(
    Efeito.CRIACAO, cli="gerar-capa", antigo="notion.generate_cover",
    disponibilidade=Disponibilidade.LOCAL,
)
def gerar_capa(
    contexto: Contexto, titulo: str, subtitulo: str, saida_png: str, estilo: str = "claro"
) -> dict[str, Any]:
    """Desenha uma capa 1500x600 original (tipografia e formas abstratas). Cria arquivo local."""

    from pathlib import Path

    from felixo_notion_mcp.integrations import imagens

    saida = imagens.gerar_capa(
        texto_obrigatorio(titulo, "titulo"),
        subtitulo,
        Path(texto_obrigatorio(saida_png, "saida_png")),
        estilo=estilo,
    )
    return {"capa": str(saida), "bytes": saida.stat().st_size}


@operacao(
    Efeito.CRIACAO, cli="importar-artigos", antigo="notion.import_articles",
    disponibilidade=Disponibilidade.LOCAL,
)
def importar_artigos(
    contexto: Contexto,
    pasta_rascunhos: str,
    database_id: str,
    opcoes_livres: list[str] | None = None,
    nao_completar: list[str] | None = None,
    dry_run: bool = True,
    opcoes_novas: list[str] | None = None,
    paralelo: int = 1,
) -> dict[str, Any]:
    """Grava rascunhos (``<chave>.json``/``.md``) numa biblioteca sem duplicar nem apagar.

    ``<chave>.sinopse.md``, opcional, abre o corpo da linha nova; ``sem_sinopse`` lista as que
    ficaram sem.

    Args:
        pasta_rascunhos: Pasta local com os rascunhos.
        database_id: Database de destino.
        opcoes_livres: Colunas em que qualquer opção nova de select pode ser criada.
        nao_completar: ``"COLUNA=VALOR"``: linha com esse valor não é completada.
        dry_run: Só mostra o plano.
        opcoes_novas: ``"COLUNA=VALOR"``: opções de select que podem ser criadas.
        paralelo: Linhas gravadas ao mesmo tempo.
    """

    from pathlib import Path

    from felixo_notion_mcp.services import biblioteca

    return biblioteca.importar_artigos(
        biblioteca.carregar_rascunhos(
            Path(texto_obrigatorio(pasta_rascunhos, "pasta_rascunhos"))
        ),
        texto_obrigatorio(database_id, "database_id"),
        cliente=contexto.cliente,
        opcoes_novas=biblioteca.ler_opcoes_novas(opcoes_novas or []),
        opcoes_livres=opcoes_livres or [],
        nao_completar=biblioteca.ler_pares(nao_completar or [], "--nao-completar"),
        paralelo=paralelo,
        dry_run=dry_run,
        progresso=contexto.progresso,
    )


@operacao(Efeito.CRIACAO, cli="ajustar-imagem", disponibilidade=Disponibilidade.LOCAL)
def ajustar_imagem(
    contexto: Contexto,
    origem: str,
    destino: str,
    limite_mb: float | None = None,
    largura: int = 1400,
) -> dict[str, Any]:
    """Reduz largura e peso de uma imagem local (JPEG), até caber em ``limite_mb`` se informado."""

    from pathlib import Path

    from felixo_notion_mcp.integrations import imagens

    entrada = Path(texto_obrigatorio(origem, "origem"))
    alvo = Path(texto_obrigatorio(destino, "destino"))
    if limite_mb:
        limite = int(limite_mb * 1024 * 1024)
        saida = imagens.caber_em(entrada, alvo, limite, largura_inicial=largura)
    else:
        saida = imagens.reduzir(entrada, alvo, largura_max=largura)
    return {"imagem": str(saida), "bytes": saida.stat().st_size}


@operacao(Efeito.CRIACAO, cli="blog-para-biblioteca", disponibilidade=Disponibilidade.LOCAL)
def blog_para_biblioteca(
    contexto: Contexto,
    repo: str,
    base_url: str,
    mapa: str,
    pdfs: str,
    rascunhos: str,
    licenca: str = "",
    limite: int | None = None,
    so_rascunhos: bool = False,
    paralelo: int = 4,
    pasta_cache_imagens: str | None = None,
    largura_imagens: int = 1400,
    qualidade_imagens: int = 82,
    limite_upload_mb: float = 5,
    tempo_limite_s: int = 300,
) -> dict[str, Any]:
    """Transforma os posts de um blog Hugo local em PDFs e rascunhos para ``importar_artigos``.

    Não altera o Notion. ``mapa`` é o arquivo (ou o nome de um embutido) que liga categorias a
    colunas; ``pdfs`` e ``rascunhos`` são as pastas de saída.
    """

    from pathlib import Path

    from felixo_notion_mcp.services import blog_hugo, organizacao

    opcoes = blog_hugo.OpcoesLote(
        repo=Path(texto_obrigatorio(repo, "repo")),
        base_url=base_url,
        mapa=organizacao.carregar_mapa(mapa),
        licenca=licenca,
        pdfs=Path(texto_obrigatorio(pdfs, "pdfs")),
        rascunhos=Path(texto_obrigatorio(rascunhos, "rascunhos")),
        paralelo=paralelo,
        limite=limite,
        reduzir_imagens=Path(pasta_cache_imagens) if pasta_cache_imagens else None,
        largura_imagens=largura_imagens,
        qualidade_imagens=qualidade_imagens,
        limite_upload_mb=limite_upload_mb,
        tempo_limite_s=tempo_limite_s,
        so_rascunhos=so_rascunhos,
    )
    return blog_hugo.gerar_lote(opcoes, progresso=contexto.progresso)


@operacao(Efeito.CRIACAO, cli="sinopses-pendentes", disponibilidade=Disponibilidade.LOCAL)
def sinopses_pendentes(
    contexto: Contexto,
    database_id: str,
    saida: str,
    repo_blog: str | None = None,
    base_url: str | None = None,
    coluna_url: str = "URL da fonte",
    coluna_data: str = "Data de lançamento",
    lote: int = 25,
    paralelo: int = 3,
) -> dict[str, Any]:
    """Separa as linhas sem sinopse e grava em ``saida`` os dossiês para quem vai redigir.

    Não altera o Notion. Com ``repo_blog`` (Hugo) e ``base_url``, usa o texto do post.
    """

    from pathlib import Path

    from felixo_notion_mcp.services import sinopses as svc

    return svc.montar_pendentes(
        texto_obrigatorio(database_id, "database_id"),
        Path(texto_obrigatorio(saida, "saida")),
        cliente=contexto.cliente,
        repo_blog=Path(repo_blog) if repo_blog else None,
        base_url=base_url,
        coluna_url=coluna_url,
        coluna_data=coluna_data,
        lote=lote,
        paralelo=paralelo,
        progresso=contexto.progresso,
    )


@operacao(Efeito.LEITURA, cli="sinopses-validar", disponibilidade=Disponibilidade.LOCAL)
def sinopses_validar(
    contexto: Contexto,
    database_id: str,
    pasta: str,
    complemento: bool = False,
    coluna_data: str = "Data de lançamento",
    coluna_autor: str = "Author",
    ids_esperados: list[str] | None = None,
) -> dict[str, Any]:
    """Confere os ``<id>.md`` de sinopse de uma pasta antes de ``sinopses_gravar``.

    Falha com a lista dos problemas. ``complemento`` valida o formato B; ``ids_esperados``, que
    nenhum arquivo falte.
    """

    from pathlib import Path

    from felixo_notion_mcp.domain import sinopse
    from felixo_notion_mcp.services import conteudo
    from felixo_notion_mcp.services import sinopses as svc

    linhas = conteudo.listar_linhas(
        texto_obrigatorio(database_id, "database_id"), propriedades=True, cliente=contexto.cliente
    )
    relatorio = svc.validar_pasta(
        Path(texto_obrigatorio(pasta, "pasta")),
        linhas,
        formato=sinopse.FORMATO_B if complemento else sinopse.FORMATO_A,
        coluna_data=coluna_data,
        coluna_autor=coluna_autor,
        ids_esperados=ids_esperados,
    )
    if not relatorio.ok:
        raise ValueError(relatorio.descricao({linha["id"]: linha["titulo"] for linha in linhas}))
    return {"arquivos": relatorio.arquivos, "com_problema": 0, "faltando": 0}


@operacao(Efeito.CRIACAO, cli="sinopses-gravar", disponibilidade=Disponibilidade.LOCAL)
def sinopses_gravar(
    contexto: Contexto,
    pasta: str,
    complemento: bool = False,
    log: str | None = None,
    paralelo: int = 3,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Grava as sinopses de uma pasta no corpo das páginas, sem apagar nada.

    Repetir não duplica. ``complemento`` usa o formato B, depois da Sinopse atual; ``log`` é um
    JSON local que guarda o que já foi feito.
    """

    from pathlib import Path

    from felixo_notion_mcp.services import sinopses as svc

    return svc.gravar_pasta(
        Path(texto_obrigatorio(pasta, "pasta")),
        cliente=contexto.cliente,
        complemento=complemento,
        dry_run=dry_run,
        log=Path(log) if log else None,
        paralelo=paralelo,
        progresso=contexto.progresso,
    )
