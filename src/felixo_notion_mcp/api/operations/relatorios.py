"""Operações dos Relatórios diários: escrever o do dia, reconstruir do git e exportar."""

from __future__ import annotations

from typing import Any

from felixo_notion_mcp.api.operations.entrada import (
    markdown_opcional,
    texto_obrigatorio,
    texto_opcional,
)
from felixo_notion_mcp.api.operations.registro import (
    Contexto,
    Disponibilidade,
    Efeito,
    operacao,
)

#: Acima disto, uma coluna de resumo parou de ser resumo. Não é um limite
#: rígido do Notion — é o ponto em que vale avisar em vez de deixar passar
#: quieto. Medido em 09/09/2026: mais de um agente (este incluído) despejou o
#: relato do dia inteiro na coluna "O que fiz" (até 7 mil caracteres numa
#: linha só) e deixou o corpo da página vazio — exatamente o que esta operação
#: existe para não deixar acontecer de novo.
_LIMIAR_PROPRIEDADE_CURTA = 400


@operacao(Efeito.CRIACAO, cli="relatorio-do-dia")
def relatorio_do_dia(
    contexto: Contexto,
    database_id: str,
    corpo: str | None = None,
    data: str | None = None,
    resumo: str | None = None,
    o_que_fiz: str | None = None,
    bloqueios: str | None = None,
    proximos_passos: str | None = None,
    status: str | None = None,
    area: str | None = None,
    permitir_corpo_vazio: bool = False,
) -> dict[str, Any]:
    """Cria ou complementa a linha de um dia num database de Relatórios diários.

    Idempotente pela data: num dia que já existe, o corpo novo entra depois do que já estava e
    as colunas ficam como estão.

    Args:
        database_id: Database dos relatórios.
        corpo: O relato completo, em Markdown. SEMPRE vai aqui, nunca numa coluna.
        data: ``AAAA-MM-DD`` (padrão: hoje).
        resumo: Uma frase que se entende sozinha.
        o_que_fiz: Poucas linhas.
        bloqueios: Limitações, resumidas.
        proximos_passos: O que vem depois.
        status: Valor da coluna "Status".
        area: Valor da coluna "Área".
        permitir_corpo_vazio: Uso excepcional: grava só as colunas.

    Returns:
        Um dict com ``data``, ``id``, ``acao``, ``blocos_escritos``, ``url`` e, se uma coluna
        ficou longa demais, ``avisos``.
    """

    from datetime import date

    from felixo_notion_mcp.domain import properties as p
    from felixo_notion_mcp.services import relatorios_diarios as svc

    relato = markdown_opcional(corpo)
    if not relato and not permitir_corpo_vazio:
        raise ValueError(
            "--corpo está vazio. O relato completo do dia vai no corpo da página, "
            "nunca numa propriedade — se não há mesmo nada a registrar hoje além "
            "das colunas, use --permitir-corpo-vazio."
        )

    avisos: list[str] = []
    propriedades: dict[str, Any] = {}
    for flag, coluna, valor in (
        ("--resumo", "Resumo", resumo),
        ("--o-que-fiz", "O que fiz", o_que_fiz),
        ("--bloqueios", "Bloqueios", bloqueios),
        ("--proximos-passos", "Próximos passos", proximos_passos),
    ):
        texto = texto_opcional(valor)
        if texto is None:
            continue
        if len(texto) > _LIMIAR_PROPRIEDADE_CURTA:
            avisos.append(
                f"{flag} tem {len(texto)} caracteres — isso parece relato, não "
                f"resumo. Considere mover o texto para --corpo e deixar {flag} "
                "só com o essencial escaneável."
            )
        propriedades[coluna] = p.rich_text(texto)
    if status:
        propriedades["Status"] = p.status(status)
    if area:
        propriedades["Área"] = p.select(area)

    (relatorio,) = svc.publicar_relatorios(
        texto_obrigatorio(database_id, "database_id"),
        [
            svc.RelatorioDiario(
                data=texto_opcional(data) or date.today().isoformat(),
                corpo_markdown=relato or "",
                propriedades=propriedades,
            )
        ],
        cliente=contexto.cliente,
    ).relatorios
    return {
        "data": relatorio.data,
        "id": relatorio.page_id,
        "acao": relatorio.acao,
        "blocos_escritos": relatorio.blocos_escritos,
        "url": relatorio.url,
        **({"avisos": avisos} if avisos else {}),
    }


@operacao(Efeito.CRIACAO, cli="relatorios-do-git", disponibilidade=Disponibilidade.LOCAL)
def relatorios_do_git(
    contexto: Contexto,
    database_id: str,
    repositorios: dict[str, str] | None = None,
    descobrir: list[str] | None = None,
    desde: str | None = None,
    ate: str | None = None,
    autor: str | None = None,
    area: str | None = None,
    status: str | None = None,
    sem_estatisticas: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Reconstrói relatórios diários do histórico de vários repositórios locais, um por dia.

    Idempotente pela data: dia que já tem relatório é complementado, nunca sobrescrito, e as
    colunas dele ficam intactas, porque costumam contar o mesmo dia com mais contexto.

    Args:
        database_id: Database dos relatórios.
        repositorios: ``nome no relatório -> caminho do repositório``.
        descobrir: Pastas a varrer (até 3 níveis); inclui todo repositório git encontrado.
        desde: Primeiro dia, ``AAAA-MM-DD``.
        ate: Último dia, ``AAAA-MM-DD``.
        autor: Filtro de autor, como ``git --author``.
        area: Valor da coluna "Área" nos dias novos.
        status: Valor da coluna "Status" nos dias novos.
        sem_estatisticas: Não coleta arquivos e linhas por commit.
        dry_run: Só mostra os dias que seriam escritos.
    """

    from pathlib import Path

    from felixo_notion_mcp.domain import properties as p
    from felixo_notion_mcp.services import historico_repositorios as historico
    from felixo_notion_mcp.services import relatorios_diarios as svc

    destino = texto_obrigatorio(database_id, "database_id")
    escolhidos = [
        historico.Repositorio.de_par(nome, caminho)
        for nome, caminho in (repositorios or {}).items()
    ]
    # A deduplicação é pelo CAMINHO RESOLVIDO, nunca pelo nome: quem informa um repositório
    # costuma dar a ele um nome de produto diferente do nome da pasta, e comparar nomes
    # deixaria o mesmo repositório entrar duas vezes, com os commits repetidos.
    ja_incluidos = {Path(r.caminho).resolve() for r in escolhidos}
    for raiz in descobrir or []:
        for encontrado in historico.descobrir_repositorios(raiz):
            caminho = Path(encontrado.caminho).resolve()
            if caminho not in ja_incluidos:
                ja_incluidos.add(caminho)
                escolhidos.append(encontrado)
    if not escolhidos:
        raise ValueError(
            "Informe ao menos um repositório: "
            '--repo "Nome do projeto=/caminho/do/repo" ou --descobrir /pasta/raiz.'
        )

    dias = historico.consolidar_dias(
        escolhidos,
        desde=texto_opcional(desde) or "",
        ate=texto_opcional(ate) or "",
        autor=texto_opcional(autor) or "",
        com_estatisticas=not sem_estatisticas,
    )
    if dry_run:
        return {
            "dry_run": True,
            "dias": len(dias),
            "commits": sum(dia.total_commits for dia in dias),
            "previa": [
                {
                    "data": dia.data,
                    "commits": dia.total_commits,
                    "projetos": list(dia.repositorios),
                    "resumo": dia.resumo(),
                }
                for dia in dias
            ],
        }

    comuns: dict[str, Any] = {}
    if texto_opcional(area):
        comuns["Área"] = p.select(texto_opcional(area))
    if status:
        comuns["Status"] = p.status(status)
    resultado = svc.publicar_relatorios(
        destino,
        [
            svc.RelatorioDiario(
                data=dia.data,
                corpo_markdown=historico.corpo_markdown(dia),
                propriedades={
                    "Resumo": p.rich_text(dia.resumo()),
                    "O que fiz": p.rich_text(dia.o_que_fiz()),
                    **comuns,
                },
            )
            for dia in dias
        ],
        cliente=contexto.cliente,
    )
    return {
        "dias": len(resultado.relatorios),
        "criadas": resultado.criadas,
        "complementadas": resultado.complementadas,
        "paginas": [
            {"data": r.data, "acao": r.acao, "id": r.page_id, "blocos": r.blocos_escritos}
            for r in resultado.relatorios
        ],
    }


@operacao(Efeito.CRIACAO, cli="exportar-docx", disponibilidade=Disponibilidade.LOCAL)
def exportar_docx(
    contexto: Contexto,
    database_id: str,
    de: str,
    ate: str,
    saida: str,
    campo_data: str = "Data",
) -> dict[str, Any]:
    """Exporta relatórios diários para DOCX numa pasta local, um arquivo por dia.

    Não altera o Notion. ``de`` e ``ate`` em ``AAAA-MM-DD``; ``campo_data`` é a coluna de data
    do filtro.
    """

    from felixo_notion_mcp.services import relatorios_docx as svc

    return svc.exportar_relatorios_docx(
        database_id=texto_obrigatorio(database_id, "database_id"),
        data_inicio=texto_obrigatorio(de, "de"),
        data_fim=texto_obrigatorio(ate, "ate"),
        saida=texto_obrigatorio(saida, "saida"),
        campo_data=texto_obrigatorio(campo_data, "campo_data"),
        cliente=contexto.cliente,
    )
