"""Gravar uma linha de database na ordem segura: colunas, relação de projeto e corpo.

Junta ``propriedades`` (as colunas), ``preflight`` (a URL de referência resolve o ``Projeto``) e
``conteudo`` (o corpo). É a mesma sequência para a linha nova e a editada, em toda borda.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from felixo_notion_mcp import NotionClient
from felixo_notion_mcp.core.exceptions import CriacaoIncompletaError
from felixo_notion_mcp.core.utils import chave_de_id
from felixo_notion_mcp.services import conteudo as svc_conteudo
from felixo_notion_mcp.services import preflight as svc_preflight
from felixo_notion_mcp.services import propriedades as svc_propriedades
from felixo_notion_mcp.services import relacoes as svc_relacoes


def precisa_de_preflight(
    valores: Mapping[str, str], *, estrito: bool = False, dry_run: bool = False
) -> bool:
    """Decide quando vale abrir a leitura adicional do contrato de projeto."""

    if estrito or dry_run:
        return True
    nomes = {str(chave).casefold() for chave in valores}
    return bool(
        nomes
        & {
            svc_preflight.COLUNA_PROJETO.casefold(),
            svc_preflight.COLUNA_URL_REFERENCIA.casefold(),
        }
    )


def aplicar_relacao(
    page_id: str, resultado: svc_preflight.ResultadoPreflight, *, cliente: NotionClient
) -> dict[str, Any] | None:
    """Corrige a relation planejada e confirma o estado final por releitura."""

    if resultado.projeto is None or resultado.coluna_relacao is None:
        return None
    coluna = resultado.coluna_relacao
    for antigo in resultado.remover_relacoes:
        svc_relacoes.relacionar(page_id, antigo, coluna, desfazer=True, cliente=cliente)
    relacao = svc_relacoes.relacionar(page_id, resultado.projeto.id, coluna, cliente=cliente)
    pagina = cliente.obter_pagina(page_id)
    propriedades = pagina.get("properties") or {}
    ids = svc_preflight.ids_relacao(propriedades.get(coluna))
    esperado = chave_de_id(resultado.projeto.id)
    if not any(chave_de_id(item) == esperado for item in ids):
        raise ValueError(
            f"A relation '{coluna}' não confirmou o projeto {resultado.projeto.id} "
            f"na linha {page_id}; releia a linha antes de tentar outra criação."
        )
    return relacao


def gravar_edicao(
    page_id: str,
    valores: dict[str, str],
    acrescentos: dict[str, str],
    preflight: svc_preflight.ResultadoPreflight | None,
    *,
    cliente: NotionClient,
) -> dict[str, Any]:
    """Grava uma edição já planejada: as colunas e a relation do preflight.

    ``valores`` são os pedidos por quem chamou. O preflight tira ``Projeto`` deles;
    quando era a única coluna, não sobra nada para ``editar_linha``, que recusa
    chamada vazia, e só a relation é gravada.
    """

    if preflight is None:
        return svc_propriedades.editar_linha(page_id, valores, acrescentos, cliente=cliente)
    if valores and not preflight.valores and not acrescentos:
        if preflight.projeto is None:
            # Nada a gravar: responder sucesso esconderia que o projeto não foi ligado.
            raise ValueError(" ".join(preflight.avisos))
        dados: dict[str, Any] = {"id": page_id, "atualizadas": {}}
    else:
        dados = svc_propriedades.editar_linha(
            page_id, preflight.valores, acrescentos, cliente=cliente
        )
    dados["preflight"] = preflight.para_dict()
    if preflight.projeto is not None:
        dados["relacao_projeto"] = aplicar_relacao(page_id, preflight, cliente=cliente)
    return dados


def editar_linha(
    page_id: str,
    valores: dict[str, str],
    acrescentos: dict[str, str],
    *,
    estrito: bool = False,
    dry_run: bool = False,
    cliente: NotionClient,
) -> dict[str, Any]:
    """Edita as colunas de uma linha; com ``dry_run``, só devolve o plano."""

    preflight: svc_preflight.ResultadoPreflight | None = None
    if precisa_de_preflight(valores, estrito=estrito, dry_run=dry_run):
        preflight = svc_preflight.preflight_editar(
            page_id, valores, acrescentos, cliente=cliente, estrito=estrito
        )
    if dry_run and preflight is not None:
        return {
            "id": page_id,
            "dry_run": True,
            "escrever": False,
            "propriedades_planejadas": dict(preflight.valores),
            "acrescimos_planejados": dict(acrescentos),
            "preflight": preflight.para_dict(),
        }
    return gravar_edicao(page_id, valores, acrescentos, preflight, cliente=cliente)


def plano_de_criacao(
    nome: str,
    database_id: str | None,
    valores: Mapping[str, str],
    conteudo: str | None,
    preflight: svc_preflight.ResultadoPreflight | None,
) -> dict[str, Any]:
    """O que a criação gravaria, para quem pediu ``dry_run``."""

    plano: dict[str, Any] = {
        "nome": nome,
        "database_id": database_id,
        "dry_run": True,
        "escrever": False,
        "propriedades_planejadas": dict(valores),
        "conteudo_planejado": bool(conteudo),
    }
    if preflight is not None:
        plano["preflight"] = preflight.para_dict()
    return plano


def escrever_corpo_novo(page_id: str, conteudo: str, *, cliente: NotionClient) -> dict[str, Any]:
    """Escreve o corpo de uma linha recém-criada."""

    escrita = svc_conteudo.escrever_conteudo(
        page_id,
        conteudo,
        # A linha acabou de nascer vazia: não há database dentro dela.
        mesmo_com_database=True,
        cliente=cliente,
    )
    return {
        "blocos_anexados": escrita.anexados,
        "blocos_criados": [vars(bloco) for bloco in escrita.criados],
    }


def completar_linha_nova(
    page_id: str,
    valores: dict[str, str],
    conteudo: str | None,
    preflight: svc_preflight.ResultadoPreflight | None,
    *,
    cliente: NotionClient,
) -> dict[str, Any]:
    """Grava o resto de uma linha que acabou de ser criada e devolve os campos a mais.

    Raises:
        CriacaoIncompletaError: Algo falhou depois de a linha existir. O ID vai junto, para
            quem chamou completar a linha em vez de criar outra.
    """

    dados: dict[str, Any] = {}
    try:
        if valores:
            dados["propriedades"] = svc_propriedades.editar_linha(
                page_id, valores, cliente=cliente
            )["atualizadas"]
        if preflight is not None:
            dados["preflight"] = preflight.para_dict()
            if preflight.projeto is not None:
                dados["relacao_projeto"] = aplicar_relacao(page_id, preflight, cliente=cliente)
        if conteudo:
            dados.update(escrever_corpo_novo(page_id, conteudo, cliente=cliente))
    except Exception as erro:  # noqa: BLE001 - o id precisa sobreviver ao erro
        raise CriacaoIncompletaError(page_id, erro) from erro
    return dados
