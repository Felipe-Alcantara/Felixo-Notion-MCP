"""Operações sobre o workspace inteiro ou a estrutura de um projeto."""

from __future__ import annotations

from typing import Any, Literal

from felixo_notion_mcp.api.operations.entrada import texto_obrigatorio, texto_opcional
from felixo_notion_mcp.api.operations.registro import (
    Contexto,
    Disponibilidade,
    Efeito,
    operacao,
)


@operacao(Efeito.CRIACAO, cli="mapear", so_local=("saida", "html"))
def mapear(
    contexto: Contexto,
    query: str | None = None,
    limite_duplicatas: int = 10,
    page_size: int = 100,
    saida: str | None = None,
    html: str | None = None,
) -> dict[str, Any]:
    """Resume o que a integração vê: totais, raízes, títulos repetidos e órfãos.

    Não altera o Notion. ``saida`` (JSON) e ``html`` gravam o mapa completo em arquivos locais,
    com as linhas de cada database.
    """

    from pathlib import Path

    from felixo_notion_mcp import construir_inventario
    from felixo_notion_mcp.services import mapa_workspace as svc

    itens = contexto.cliente.buscar(
        query=texto_opcional(query), page_size=page_size, buscar_todos=True
    )
    inventario = construir_inventario(itens)
    json_saida, html_saida = texto_opcional(saida), texto_opcional(html)
    arquivos: dict[str, str] = {}
    if json_saida or html_saida:
        arquivos = svc.gravar_mapa(
            svc.montar_mapa(inventario, cliente=contexto.cliente),
            json_saida=Path(json_saida) if json_saida else None,
            html=Path(html_saida) if html_saida else None,
        )
    duplicatas = [
        {"titulo": titulo, "ids": [item.id for item in grupo]}
        for titulo, grupo in inventario.duplicatas.items()
    ]
    return {
        **({"arquivos": arquivos} if arquivos else {}),
        "total_itens": len(inventario.itens),
        "total_paginas": inventario.total_paginas,
        "total_databases": inventario.total_databases,
        "total_raizes": len(inventario.raizes),
        "total_duplicatas": len(inventario.duplicatas),
        "total_orfaos": len(inventario.orfaos),
        "duplicatas": duplicatas[:limite_duplicatas],
    }


@operacao(Efeito.CRIACAO, cli="inventario", disponibilidade=Disponibilidade.LOCAL)
def inventario(
    contexto: Contexto, saida: str, filtro: Literal["page", "database"] | None = None
) -> dict[str, Any]:
    """Grava num JSON local cada página e database visível, com datas, caminho e colunas.

    Não altera o Notion. Leva cerca de 1 minuto para 4 mil itens. O arquivo é a entrada de
    ``baixar_corpos``.
    """

    import time
    from pathlib import Path

    from felixo_notion_mcp.services import inventario_workspace as svc

    destino = Path(texto_obrigatorio(saida, "saida"))
    inicio = time.monotonic()
    registros = svc.varrer_workspace(filtro=filtro, cliente=contexto.cliente)
    svc.salvar_inventario(registros, destino)
    return {
        "saida": str(destino.resolve()),
        **svc.resumir(registros),
        "segundos": round(time.monotonic() - inicio, 1),
    }


@operacao(Efeito.CRIACAO, cli="baixar-corpos", disponibilidade=Disponibilidade.LOCAL)
def baixar_corpos(
    contexto: Contexto,
    inventario: str,
    destino: str,
    ignorar_caminhos: list[str] | None = None,
    ignorar_databases: list[str] | None = None,
    somente_databases: list[str] | None = None,
    priorizar: str | None = None,
    limite: int | None = None,
    trabalhadores: int = 3,
    incluir_arquivados: bool = False,
) -> dict[str, Any]:
    """Baixa para uma pasta local o Markdown das páginas de um ``inventario``.

    Não altera o Notion. É demorado e retomável: repetir pula o que já baixou. Use ``limite``
    para rodar em partes.

    Args:
        inventario: JSON gravado por ``inventario``.
        destino: Pasta dos ``<id>.md``.
        ignorar_caminhos: Prefixos de caminho a pular, com " / " entre níveis.
        ignorar_databases: IDs de databases a pular.
        somente_databases: Só as linhas destes databases.
        priorizar: Expressão regular: nos databases grandes, baixa antes as linhas que casam.
        limite: No máximo N páginas nesta rodada.
        trabalhadores: Downloads simultâneos (o Notion limita cerca de 3 por segundo).
        incluir_arquivados: Baixa também os itens arquivados.
    """

    import re
    from pathlib import Path

    from felixo_notion_mcp.services import corpos as svc
    from felixo_notion_mcp.services import inventario_workspace

    registros = inventario_workspace.carregar_inventario(
        Path(texto_obrigatorio(inventario, "inventario"))
    )
    padrao = None
    if texto_opcional(priorizar):
        try:
            padrao = re.compile(priorizar or "", re.IGNORECASE)
        except re.error as exc:
            raise ValueError(f"--priorizar não é uma expressão regular válida: {exc}") from exc
    paginas = svc.selecionar_paginas(
        registros,
        ignorar_caminhos=ignorar_caminhos or [],
        ignorar_databases=ignorar_databases or [],
        somente_databases=somente_databases or None,
        incluir_arquivados=incluir_arquivados,
    )
    return svc.baixar_corpos(
        svc.ordenar_por_prioridade(paginas, priorizar=padrao),
        Path(texto_obrigatorio(destino, "destino")),
        trabalhadores=trabalhadores,
        limite=limite,
        ao_progredir=contexto.progresso,
        cliente=contexto.cliente,
    ).para_dict()


@operacao(Efeito.LEITURA, cli="buscar-conteudo", disponibilidade=Disponibilidade.LOCAL)
def buscar_conteudo(
    contexto: Contexto,
    pasta: str,
    expressao: str,
    margem: int = 90,
    max_trechos: int = 4,
    limite: int | None = None,
    com_acentos: bool = False,
    diferenciar_caixa: bool = False,
) -> dict[str, Any]:
    """Procura uma expressão regular no texto completo baixado por ``baixar_corpos``.

    ``buscar`` casa só o título; esta lê a ``pasta`` local. Por padrão ignora acentos e caixa.
    ``margem`` são os caracteres de cada lado do trecho; ``max_trechos``, quantos por página;
    ``limite``, o máximo de páginas.
    """

    from pathlib import Path

    from felixo_notion_mcp.services import busca_conteudo as svc

    ocorrencias = svc.buscar_no_conteudo(
        Path(texto_obrigatorio(pasta, "pasta")),
        expressao,
        ignorar_acentos=not com_acentos,
        ignorar_caixa=not diferenciar_caixa,
        contexto=margem,
        max_trechos=max_trechos,
        limite=limite,
    )
    return {
        "pasta": pasta,
        "expressao": expressao,
        "total_paginas": len(ocorrencias),
        "ocorrencias": [ocorrencia.para_dict() for ocorrencia in ocorrencias],
    }


@operacao(Efeito.LEITURA, cli="inspecionar-estrutura")
def inspecionar_estrutura(
    contexto: Contexto, pagina_id: str, profundidade: int = 3
) -> dict[str, Any]:
    """Lê a árvore de subpáginas e databases de uma página, até ``profundidade`` níveis."""

    from felixo_notion_mcp.services import estrutura_projeto as svc

    return svc.inspecionar_estrutura(
        texto_obrigatorio(pagina_id, "pagina_id"),
        profundidade=profundidade,
        cliente=contexto.cliente,
    ).para_dict()


@operacao(Efeito.CRIACAO, cli="clonar-estrutura")
def clonar_estrutura(
    contexto: Contexto, pagina_referencia_id: str, pagina_destino_id: str
) -> dict[str, Any]:
    """Copia a forma de uma página de projeto para outra, sem o conteúdo da origem.

    Leva os títulos das subpáginas e o schema dos databases. ``ignorados`` diz o que não foi.
    """

    from felixo_notion_mcp.services import estrutura_projeto as svc

    resumo = svc.clonar_estrutura_projeto(
        texto_obrigatorio(pagina_referencia_id, "pagina_referencia_id"),
        texto_obrigatorio(pagina_destino_id, "pagina_destino_id"),
        cliente=contexto.cliente,
    )
    return {
        "subpaginas_criadas": resumo.subpaginas_criadas,
        "databases_clonados": resumo.databases_clonados,
        "ignorados": resumo.ignorados,
    }


@operacao(Efeito.CRIACAO, cli="montar-estrutura-projeto")
def montar_estrutura_projeto(contexto: Contexto, pagina_id: str) -> dict[str, Any]:
    """Aplica numa página o padrão fixo de projeto do workspace.

    São as seções "Acompanhamento" (4 subpáginas) e "Planejamento e documentação" (2 databases).
    """

    from felixo_notion_mcp.services import estrutura_projeto as svc

    resumo = svc.montar_estrutura_projeto(
        texto_obrigatorio(pagina_id, "pagina_id"), cliente=contexto.cliente
    )
    return {
        "subpaginas_criadas": resumo.subpaginas_criadas,
        "databases_criados": resumo.databases_criados,
    }
