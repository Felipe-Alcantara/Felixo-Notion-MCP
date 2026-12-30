"""Caso de uso: garantir que uma coluna exista num database já criado.

Nenhuma ferramenta do ecossistema atualiza o schema de um database existente
de forma genérica — `criar-database` só define colunas na criação;
`editar-linha`/`importar-planilha` só escrevem em colunas que já existem. Este
módulo generaliza o padrão já usado internamente por
:func:`~felixo_notion_mcp.services.inventario_github.garantir_coluna_hash` (que
adiciona só a coluna de hash do README) para qualquer coluna, em qualquer
database.
"""

from __future__ import annotations

from typing import Any

from felixo_notion_mcp import NotionClient


def _definicao_para_data_source(
    definicao: dict[str, object], *, cliente: NotionClient
) -> dict[str, Any]:
    """Adapta uma definição de coluna ao modelo de *data sources* do Notion.

    No modelo novo (``2025-09-03``) uma coluna ``relation`` aponta para um
    ``data_source_id``, não para o ``database_id`` do modelo clássico. Esta
    função resolve a fonte única do database alvo e faz a troca; qualquer
    outro tipo de coluna passa intacto.
    """

    relacao = definicao.get("relation")
    if not isinstance(relacao, dict):
        return dict(definicao)

    database_alvo = str(relacao.get("database_id") or "")
    if not database_alvo:
        return dict(definicao)

    relacao_convertida = {
        chave: valor for chave, valor in relacao.items() if chave != "database_id"
    }
    relacao_convertida["data_source_id"] = cliente.resolver_data_source(database_alvo)
    return {**definicao, "relation": relacao_convertida}


def garantir_coluna(
    database_id: str,
    nome_coluna: str,
    definicao: dict[str, object],
    *,
    cliente: NotionClient,
) -> bool:
    """Garante que ``nome_coluna`` exista no schema do database, sem apagar nada.

    A coluna é da fonte (*data source*) do database, que tem de ser uma só: com
    várias, escolher uma mudaria a errada sem avisar. Não mexe em nada se a
    coluna já existe (idempotente).

    Args:
        database_id: ID do database a alterar.
        nome_coluna: Nome da propriedade/coluna a garantir.
        definicao: Definição de schema da API do Notion para o tipo desejado
            (ex.: ``{"select": {}}``, ``{"rich_text": {}}``).
        cliente: Cliente Notion.

    Returns:
        ``True`` se a coluna foi criada agora, ``False`` se já existia.

    Raises:
        ValueError: Se ``database_id`` ou ``nome_coluna`` forem vazios.
        FonteDeDadosIndefinidaError: O database não tem exatamente uma fonte.
    """

    database_id = (database_id or "").strip()
    nome_coluna = (nome_coluna or "").strip()
    if not database_id:
        raise ValueError("database_id é obrigatório.")
    if not nome_coluna:
        raise ValueError("nome_coluna é obrigatório.")

    data_source_id = cliente.resolver_data_source(database_id)
    if nome_coluna in cliente.get_data_source(data_source_id).get("properties", {}):
        return False
    adaptada = _definicao_para_data_source(definicao, cliente=cliente)
    cliente.atualizar_data_source(data_source_id, propriedades={nome_coluna: adaptada})
    return True


def renomear_coluna(
    database_id: str,
    nome_atual: str,
    novo_nome: str,
    *,
    cliente: NotionClient,
) -> dict[str, Any]:
    """Renomeia uma propriedade já existente no schema, sem mexer nas linhas.

    Cobre a lacuna que sobra depois de :func:`garantir_coluna`: o Notion cria
    sozinho a coluna espelho de toda relação nova com um nome genérico (ex.:
    ``"Related to <database> (<coluna>)"``), e não havia como corrigir isso
    sem sair da ferramenta.

    Args:
        database_id: ID do database a alterar.
        nome_atual: Nome exato da propriedade a renomear (sensível a maiúsculas).
        novo_nome: Novo nome da propriedade.
        cliente: Cliente Notion.

    Returns:
        O *data source* atualizado.

    Raises:
        ValueError: Se ``database_id``/``nome_atual``/``novo_nome`` forem
            vazios, se ``nome_atual`` não existir no schema, ou se
            ``novo_nome`` colidir com outra coluna já existente.
        FonteDeDadosIndefinidaError: O database não tem exatamente uma fonte.
    """

    database_id = (database_id or "").strip()
    nome_atual = (nome_atual or "").strip()
    novo_nome = (novo_nome or "").strip()
    if not database_id:
        raise ValueError("database_id é obrigatório.")
    if not nome_atual:
        raise ValueError("nome_atual é obrigatório.")
    if not novo_nome:
        raise ValueError("novo_nome é obrigatório.")

    data_source_id = cliente.resolver_data_source(database_id)
    propriedades = cliente.get_data_source(data_source_id).get("properties", {})
    if nome_atual not in propriedades:
        raise ValueError(f"Coluna {nome_atual!r} não existe no schema.")
    if novo_nome != nome_atual and novo_nome in propriedades:
        raise ValueError(f"Já existe uma coluna chamada {novo_nome!r}.")
    return cliente.atualizar_data_source(
        data_source_id, propriedades={nome_atual: {"name": novo_nome}}
    )


def remover_coluna(
    database_id: str,
    nome_coluna: str,
    *,
    cliente: NotionClient,
) -> dict[str, Any]:
    """Remove uma coluna do schema — os valores dela somem de todas as linhas.

    Destrutivo: quem expõe (CLI/MCP) deve pedir confirmação explícita. Serve,
    por exemplo, para desfazer as colunas que o Notion **acrescenta** ao schema
    do destino quando uma linha é movida entre databases (medido em
    2026-09-27; ver :mod:`felixo_notion_mcp.services.movimentacao`). A coluna de
    título não pode ser removida. A remoção é ``{nome: null}`` no PATCH da fonte.

    Args:
        database_id: ID do database.
        nome_coluna: Nome exato da coluna (sensível a maiúsculas).
        cliente: Cliente Notion.

    Returns:
        ``{"database_id", "coluna", "tipo"}`` da coluna removida.

    Raises:
        ValueError: IDs vazios, coluna inexistente (com as disponíveis) ou
            coluna de título.
        FonteDeDadosIndefinidaError: O database não tem exatamente uma fonte.
    """

    database_id = (database_id or "").strip()
    nome_coluna = (nome_coluna or "").strip()
    if not database_id:
        raise ValueError("database_id é obrigatório.")
    if not nome_coluna:
        raise ValueError("nome_coluna é obrigatório.")

    data_source_id = cliente.resolver_data_source(database_id)
    propriedades = cliente.get_data_source(data_source_id).get("properties", {})
    definicao = propriedades.get(nome_coluna)
    if not isinstance(definicao, dict):
        disponiveis = ", ".join(sorted(propriedades)) or "(nenhuma)"
        raise ValueError(
            f"Coluna {nome_coluna!r} não existe no schema. Disponíveis: {disponiveis}"
        )
    tipo = str(definicao.get("type") or "")
    if tipo == "title":
        raise ValueError(f"A coluna de título ({nome_coluna!r}) não pode ser removida.")
    cliente.atualizar_data_source(data_source_id, propriedades={nome_coluna: None})
    return {"database_id": database_id, "coluna": nome_coluna, "tipo": tipo}
