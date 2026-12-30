"""Operações do Registro diário."""

from __future__ import annotations

from typing import Any

from felixo_notion_mcp.api.operations.entrada import (
    markdown_opcional,
    texto_obrigatorio,
    texto_opcional,
)
from felixo_notion_mcp.api.operations.registro import Contexto, Efeito, operacao


@operacao(Efeito.CRIACAO, cli="registro-diario garantir", antigo="notion.ensure_daily_log_day")
def registro_diario_garantir(
    contexto: Contexto,
    database_id: str,
    data: str,
    status: str = "Aberto",
    valores: dict[str, str] | None = None,
    conteudo: str | None = None,
) -> dict[str, Any]:
    """Cria a linha de um dia no Registro diário só se ela não existir (nunca duplica).

    Ferramenta de escrita — requer confirmação do usuário. ``data`` em ``AAAA-MM-DD``.
    O título vira ``DD-MM-AAAA``; ``valores`` são outras colunas com informação real
    (nunca invente rotina); ``conteudo`` é o corpo em Markdown, escrito depois das
    propriedades. Se o dia já existe, nada muda e ``criado`` volta ``False``.
    """

    from datetime import date

    from felixo_notion_mcp.services import registro_diario as svc

    return svc.garantir_dia(
        texto_obrigatorio(database_id, "database_id"),
        date.fromisoformat(texto_obrigatorio(data, "data")),
        status=texto_obrigatorio(status, "status"),
        valores=valores or {},
        conteudo=markdown_opcional(conteudo),
        cliente=contexto.cliente,
    )


@operacao(Efeito.CRIACAO, cli="registro-diario pendencias", antigo="notion.carry_over_daily_log")
def registro_diario_pendencias(
    contexto: Contexto,
    database_id: str,
    data: str,
    origem_id: str | None = None,
    status: str = "Aberto",
    valores: dict[str, str] | None = None,
    fecho: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Cria o dia no Registro diário levando as tarefas não concluídas do dia anterior.

    Ferramenta de escrita — requer confirmação do usuário (``dry_run`` só mostra a
    prévia). ``data`` em ``AAAA-MM-DD``; a origem é ``origem_id`` ou o último dia
    registrado antes. Tarefa pendente vai inteira (passos e notas), bloco a bloco;
    concluída fica na origem. ``valores`` são colunas com informação real (nunca
    invente rotina); ``fecho`` é o Markdown depois das tarefas (anotações e resumo).
    Se o dia já existe, nada muda e ``criado`` volta ``False``.
    """

    from datetime import date

    from felixo_notion_mcp.services import registro_diario as svc

    return svc.levar_pendencias(
        texto_obrigatorio(database_id, "database_id"),
        date.fromisoformat(texto_obrigatorio(data, "data")),
        origem_id=texto_opcional(origem_id),
        status=texto_obrigatorio(status, "status"),
        valores=valores or {},
        fecho=markdown_opcional(fecho),
        dry_run=dry_run,
        cliente=contexto.cliente,
    )


@operacao(Efeito.ALTERACAO, cli="registro-diario estimar", antigo="notion.estimate_daily_log")
def registro_diario_estimar(
    contexto: Contexto,
    database_id: str,
    de: str,
    ate: str,
    autor: str,
    relatorios_id: str | None = None,
    trabalho: list[str] | None = None,
    aplicar: bool = False,
    sobrescrever: bool = False,
) -> dict[str, Any]:
    """Estima horas, hora de acordar, sono e produtividade de cada dia do Registro diário.

    Usa os commits do GitHub de ``autor`` (``GITHUB_TOKEN`` no ambiente para ver
    repositórios privados) e os blocos ``HH:MM–HH:MM`` dos relatórios diários
    (``relatorios_id``). ``trabalho`` são trechos de nome que contam como trabalho; o
    resto conta como projeto pessoal. Sem ``aplicar`` só mostra; com ``aplicar`` grava
    nos campos vazios (escrita — requer confirmação), e ``sobrescrever`` troca também
    os preenchidos. Banho nunca é estimado. Datas em ``AAAA-MM-DD``.
    """

    from datetime import date

    from felixo_notion_mcp.integrations.github import GitHubClient
    from felixo_notion_mcp.services import registro_diario as svc

    return svc.estimar_periodo(
        texto_obrigatorio(database_id, "database_id"),
        date.fromisoformat(texto_obrigatorio(de, "de")),
        date.fromisoformat(texto_obrigatorio(ate, "ate")),
        autor=texto_obrigatorio(autor, "autor"),
        github=GitHubClient(),
        relatorios_id=texto_opcional(relatorios_id),
        trabalho=list(trabalho or []),
        aplicar=aplicar,
        sobrescrever=sobrescrever,
        cliente=contexto.cliente,
    )
