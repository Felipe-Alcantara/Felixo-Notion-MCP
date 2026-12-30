"""Operações que levam repositórios do GitHub para o Notion."""

from __future__ import annotations

from typing import Any

from felixo_notion_mcp.api.operations.entrada import (
    inteiro_nao_negativo,
    texto_obrigatorio,
    texto_opcional,
)
from felixo_notion_mcp.api.operations.registro import Contexto, Efeito, operacao


def projeto_dict(projeto: Any) -> dict[str, Any]:
    """Serializa a referência pública de uma página de projeto."""

    return {"id": projeto.id, "url": projeto.url}


def resumo_inventario_dict(resumo: Any) -> dict[str, Any]:
    """Serializa o resumo do inventário GitHub para MCP/REST."""

    return {
        "repos_encontrados": resumo.repos_encontrados,
        "paginas_criadas": resumo.paginas_criadas,
        "paginas_atualizadas": resumo.paginas_atualizadas,
        "paginas_puladas": resumo.paginas_puladas,
        "readmes_escritos": resumo.readmes_escritos,
        "readmes_atualizados": resumo.readmes_atualizados,
        "erros": resumo.erros,
        "avisos": resumo.avisos,
    }


@operacao(Efeito.ALTERACAO, cli=None, antigo="notion.update_project_page")
def atualizar_pagina_projeto(
    contexto: Contexto,
    page_id: str,
    nome_completo: str,
    descricao: str | None = None,
    url_html: str | None = None,
    homepage: str | None = None,
    linguagem: str | None = None,
    topicos: list[str] | None = None,
    estrelas: int = 0,
    forks: int = 0,
    privado: bool = False,
    atualizado_em: str | None = None,
) -> dict[str, Any]:
    """Atualiza uma página de projeto com metadados normalizados do GitHub.

    Ferramenta de escrita idempotente — requer confirmacao do usuario.
    """

    from felixo_notion_mcp.integrations.github import RepoInfo
    from felixo_notion_mcp.services import projetos as svc

    page_id_normalizado = texto_obrigatorio(page_id, "page_id")
    nome_normalizado = texto_obrigatorio(nome_completo, "nome_completo")
    repo = RepoInfo(
        nome=nome_normalizado.rsplit("/", 1)[-1],
        nome_completo=nome_normalizado,
        descricao=texto_opcional(descricao),
        url_html=texto_opcional(url_html),
        homepage=texto_opcional(homepage),
        linguagem=texto_opcional(linguagem),
        topicos=[
            topico_normalizado
            for topico in (topicos or [])
            if (topico_normalizado := topico.strip())
        ],
        estrelas=inteiro_nao_negativo(estrelas, "estrelas"),
        forks=inteiro_nao_negativo(forks, "forks"),
        privado=privado,
        atualizado_em=texto_opcional(atualizado_em),
    )
    projeto = svc.atualizar_pagina_projeto(
        page_id_normalizado,
        repo,
        notion_client=contexto.cliente,
    )
    return projeto_dict(projeto)


@operacao(Efeito.ALTERACAO, cli="atualizar-github", antigo="notion.update_github_inventory")
def atualizar_github(
    contexto: Contexto,
    contas: list[str],
    database_id: str | None = None,
    sem_readme: bool = False,
    sem_arquivados: bool = False,
    apenas_mudancas: bool = False,
    contas_sem_readme: list[str] | None = None,
) -> dict[str, Any]:
    """Re-sincroniza o database GITHUB com propriedades e README.

    Ferramenta de escrita idempotente — requer confirmacao do usuario.

    Args:
        contas: Contas GitHub, handles ou URLs de perfil.
        database_id: Database de destino. Se omitido, usa NOTION_DATABASE_ID.
        sem_readme: Quando verdadeiro, atualiza so propriedades.
        sem_arquivados: Quando verdadeiro, ignora repositorios arquivados.
        apenas_mudancas: Quando verdadeiro, pula paginas existentes sem mudanca.
        contas_sem_readme: Contas em que o README nao e copiado.
    """

    from felixo_notion_mcp.services import inventario_github as svc

    contas_limpas = [conta.strip() for conta in contas if conta and conta.strip()]
    if not contas_limpas:
        raise ValueError("'contas' e obrigatorio")
    db_id = texto_opcional(database_id) or contexto.database_id
    if not db_id:
        raise ValueError("'database_id' e obrigatorio")
    resumo = svc.atualizar_repos(
        contas_limpas,
        db_id,
        github_client=contexto.criar_github(),
        notion_client=contexto.cliente,
        sincronizar_readme=not sem_readme,
        contas_sem_readme=contas_sem_readme or [],
        ignorar_arquivados=sem_arquivados,
        apenas_mudancas=apenas_mudancas,
    )
    return resumo_inventario_dict(resumo)
