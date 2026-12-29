"""Clonagem de databases do Notion preservando o schema completo.

Copiar um database "na mão" pela API tem armadilhas reais (descobertas em uso):

* No modelo novo, as colunas vivem no *data source*, não no database — criar o
  database só com ``title`` deixa as outras propriedades de fora.
* ``status`` não pode ser criado direto na criação do database; precisa de um
  ``PATCH`` no data source, e suas opções têm que ser recriadas.
* ``relation`` que aponta para o **próprio** database de origem deve virar uma
  auto-relação do clone (não um vínculo de volta à origem); ``relation`` para
  **outros** databases é preservada apontando para o mesmo alvo.
* As ligações entre linhas do próprio database trazem IDs da **origem**, que a
  API descarta em silêncio no clone. Só depois de criar todas as linhas dá para
  trocar cada ID pelo da cópia e gravar as ligações.
* Uma falha no meio deixaria um clone pela metade, e repetir criaria outro: o
  incompleto vai para a lixeira.
* Propriedades automáticas (``created_time``, ``created_by``, ``last_edited_time``,
  ``formula``, ``rollup``) não recebem valor ao copiar linhas.

Este módulo encapsula tudo isso atrás de :func:`clonar_database`, sem vazar
formato cru do Notion para as bordas (CLI/MCP/API).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from felixo_notion_mcp import NotionClient
from felixo_notion_mcp.core.constants import MAX_ITENS_ARRAY
from felixo_notion_mcp.core.exceptions import ClonagemIncompletaError, NotionSyncError
from felixo_notion_mcp.core.utils import chave_de_id
from felixo_notion_mcp.services.relacoes import (
    RelacaoGrandeDemaisError,
    ids_da_relacao_completa,
)

# Tipos de propriedade gerados pelo Notion: existem no schema mas não aceitam
# valor na criação/cópia de uma linha.
_PROPRIEDADES_AUTOMATICAS = frozenset(
    {
        "created_time",
        "created_by",
        "last_edited_time",
        "last_edited_by",
        "formula",
        "rollup",
        "unique_id",
        "button",
    }
)


@dataclass(frozen=True)
class _Linha:
    """Uma linha da origem pronta para copiar.

    Attributes:
        id: ID da linha na origem.
        propriedades: Valores gravados na criação da cópia.
        ligacoes: Coluna auto-referente -> IDs **da origem** ligados nela.
    """

    id: str
    propriedades: dict[str, dict[str, object]]
    ligacoes: dict[str, list[str]]


def _cliente_padrao() -> NotionClient:
    """Cria o cliente real a partir da configuração do projeto.

    Importado tardiamente para manter o módulo testável sem tocar a config.
    """

    from felixo_notion_mcp.integrations.notion import criar_cliente

    return criar_cliente()


def _fonte_unica(cliente: NotionClient, database_id: str) -> dict[str, Any]:
    """Resolve o *data source* único de um database (erro se 0 ou vários)."""

    fontes = cliente.listar_data_sources(database_id)
    if not fontes:
        raise ValueError(
            "Database sem data source acessível à integração — compartilhe-o "
            "no Notion ou confira o ID."
        )
    if len(fontes) > 1:
        raise ValueError(
            "Database com múltiplos data sources ainda não é suportado pela "
            "clonagem automática."
        )
    return fontes[0]


def _auto_relacoes(propriedades: dict[str, Any], fonte_origem_id: str) -> list[str]:
    """Colunas de relação que apontam para o próprio data source de origem."""

    colunas = []
    for nome, definicao in propriedades.items():
        rel = definicao.get("relation") or {}
        alvo = rel.get("data_source_id") or rel.get("database_id")
        if alvo and chave_de_id(alvo) == chave_de_id(fonte_origem_id):
            colunas.append(nome)
    return colunas


def _espelhos(propriedades: dict[str, Any], auto_relacoes: list[str]) -> dict[str, str]:
    """Colunas duplas da origem consigo mesma: ``coluna -> espelho``, cada par uma vez."""

    pares: dict[str, str] = {}
    for nome in auto_relacoes:
        dupla = propriedades[nome]["relation"].get("dual_property") or {}
        espelho = dupla.get("synced_property_name")
        if espelho in auto_relacoes and espelho != nome and nome not in pares.values():
            pares[nome] = espelho
    return pares


def _schema_para_clone(
    propriedades: dict[str, Any],
    *,
    auto_relacoes: list[str],
    espelhos: dict[str, str],
    fonte_destino_id: str,
    relacoes: str,
) -> dict[str, dict[str, object]]:
    """Traduz o schema da origem em payload de criação de propriedades.

    Args:
        propriedades: ``properties`` do data source de origem.
        auto_relacoes: colunas que apontam para a própria origem.
        espelhos: pares de colunas duplas da origem consigo mesma; só a primeira
            de cada par entra no schema, porque o Notion cria a outra sozinho.
        fonte_destino_id: data source do clone (alvo das auto-relações).
        relacoes: política de relações — ``"auto-novo"`` (auto-relações apontam
            para o clone, externas preservam o alvo) ou ``"texto"`` (toda
            relação vira ``rich_text``, sem vínculo).

    Returns:
        Dicionário ``nome -> definição`` pronto para ``atualizar_data_source``.
        A propriedade ``title`` é omitida (já existe no database recém-criado).
    """

    schema: dict[str, dict[str, object]] = {}
    for nome, definicao in propriedades.items():
        tipo = definicao.get("type")
        if tipo == "title":
            continue  # o database nasce com o título; não recriar.

        if tipo == "relation":
            if nome in espelhos.values():
                continue
            schema[nome] = _clonar_relacao(
                definicao,
                # Auto-relação: a origem aponta para si mesma -> o clone aponta para si.
                fonte_propria=fonte_destino_id if nome in auto_relacoes else None,
                dupla=nome in espelhos,
                relacoes=relacoes,
            )
        elif tipo in {"select", "multi_select"}:
            opcoes = definicao.get(tipo, {}).get("options", [])
            schema[nome] = {tipo: {"options": [{"name": o["name"]} for o in opcoes]}}
        elif tipo == "status":
            opcoes = definicao.get("status", {}).get("options", [])
            schema[nome] = {"status": {"options": [{"name": o["name"]} for o in opcoes]}}
        else:
            # Tipos simples (number, date, checkbox, url, email, phone, people,
            # files, rich_text, created_time, ...) clonam com a definição vazia.
            schema[nome] = {tipo: {}}
    return schema


def _clonar_relacao(
    definicao: dict[str, Any],
    *,
    fonte_propria: str | None,
    dupla: bool,
    relacoes: str,
) -> dict[str, object]:
    """Decide o alvo e o tipo de uma propriedade ``relation`` ao clonar."""

    if relacoes == "texto":
        return {"rich_text": {}}

    rel = definicao.get("relation", {})
    destino = fonte_propria or rel.get("data_source_id") or rel.get("database_id")
    if dupla:
        return {
            "relation": {
                "data_source_id": destino,
                "type": "dual_property",
                "dual_property": {},
            }
        }
    return {"relation": {"data_source_id": destino, "single_property": {}}}


def _texto_titulo(pagina: dict[str, Any]) -> tuple[str, str]:
    """Devolve ``(nome_da_propriedade_title, texto)`` de uma linha."""

    for nome, prop in pagina.get("properties", {}).items():
        if isinstance(prop, dict) and prop.get("type") == "title":
            texto = "".join(p.get("plain_text", "") for p in prop.get("title", []))
            return nome, texto
    return "", ""


def _valor_para_copia(prop: dict[str, Any]) -> dict[str, object] | None:
    """Extrai o valor copiável de uma propriedade de linha.

    Relações são preservadas (apontam para as mesmas páginas — vínculo externo)
    ou ignoradas quando o schema do clone as transformou em texto. Tipos
    automáticos retornam ``None`` (não recebem valor).
    """

    tipo = prop.get("type")
    if tipo in _PROPRIEDADES_AUTOMATICAS:
        return None
    valor = prop.get(tipo)
    if valor in (None, [], ""):
        return None
    if tipo == "relation":
        return {"relation": [{"id": r["id"]} for r in valor]}
    if tipo in {"select", "status"}:
        return {tipo: {"name": valor["name"]}}
    if tipo == "multi_select":
        return {"multi_select": [{"name": o["name"]} for o in valor]}
    if tipo == "title":
        return {"title": [{"type": "text", "text": {"content": _plano(valor)}}]}
    if tipo == "rich_text":
        return {"rich_text": [{"type": "text", "text": {"content": _plano(valor)}}]}
    # number, checkbox, date, url, email, phone, people, files copiam direto.
    return {tipo: valor}


def _plano(rich: list[dict[str, Any]]) -> str:
    """Texto puro de um array de ``rich_text``."""

    return "".join(p.get("plain_text", "") for p in rich)


def clonar_database(
    database_id: str,
    *,
    titulo: str | None = None,
    pagina_destino: str | None = None,
    com_linhas: bool = False,
    relacoes: str = "auto-novo",
    cliente: NotionClient | None = None,
) -> dict[str, Any]:
    """Clona um database com todas as propriedades, sem vínculo com a origem.

    Replica o schema completo (status, select, relações) num database novo. As
    relações que a origem fazia consigo mesma viram auto-relações do clone; as
    que apontavam para outros databases são preservadas. Opcionalmente copia as
    linhas: as ligações entre elas passam a unir as cópias, e as que vão para
    outros databases continuam apontando para as mesmas páginas.

    Args:
        database_id: ID do database de origem.
        titulo: Título do clone. Padrão: ``"<origem> (cópia)"``.
        pagina_destino: ID da página onde criar o clone. Padrão: a mesma página
            pai da origem.
        com_linhas: Quando verdadeiro, copia também as linhas da origem.
        relacoes: ``"auto-novo"`` (padrão) ou ``"texto"``. Ver
            :func:`_schema_para_clone`.
        cliente: Cliente Notion opcional (injeção para testes).

    Returns:
        ``{"id", "data_source_id", "titulo", "propriedades", "linhas_copiadas"}``.

    Raises:
        ValueError: Se a origem não tiver data source acessível ou tiver vários,
            ou se ``relacoes`` for inválido.
        RelacaoGrandeDemaisError: Uma linha tem mais de 100 ligações numa coluna
            auto-referente, o máximo que a API grava; nada foi criado.
        ClonagemIncompletaError: Uma etapa falhou depois de o clone existir; ele
            foi mandado para a lixeira, ou a exceção traz o ID para apagá-lo.
    """

    if relacoes not in {"auto-novo", "texto"}:
        raise ValueError("relacoes deve ser 'auto-novo' ou 'texto'.")

    cli = cliente or _cliente_padrao()
    fonte_origem = _fonte_unica(cli, database_id)
    fonte_origem_id = fonte_origem["id"]
    schema_origem = cli.get_data_source(fonte_origem_id).get("properties", {})

    titulo_origem = fonte_origem.get("name") or "Database"
    titulo_clone = titulo or f"{titulo_origem} (cópia)"
    destino = pagina_destino or _pagina_pai(cli, database_id)

    auto_relacoes = (
        _auto_relacoes(schema_origem, fonte_origem_id) if relacoes != "texto" else []
    )
    espelhos = _espelhos(schema_origem, auto_relacoes)
    # Lidas e conferidas antes de criar qualquer coisa: uma falha aqui não deixa rastro.
    linhas = (
        _ler_linhas(cli, fonte_origem_id, auto_relacoes=auto_relacoes, relacoes=relacoes)
        if com_linhas
        else []
    )
    colunas_a_ligar = _colunas_a_ligar(linhas, auto_relacoes, espelhos)

    # 1) Cria o database já com a propriedade title (o data source exige uma),
    #    com o mesmo nome de coluna da origem. Descobre então o data source.
    nome_title = _nome_title(schema_origem)
    criado = cli.criar_database(destino, titulo_clone, {nome_title: {"title": {}}})
    clone_id = criado["id"]
    try:
        fonte_destino_id = _fonte_unica(cli, clone_id)["id"]

        # 2) Aplica o schema completo no data source do clone.
        schema_clone = _schema_para_clone(
            schema_origem,
            auto_relacoes=auto_relacoes,
            espelhos=espelhos,
            fonte_destino_id=fonte_destino_id,
            relacoes=relacoes,
        )
        if schema_clone:
            aplicado = cli.atualizar_data_source(fonte_destino_id, propriedades=schema_clone)
            _nomear_espelhos(cli, fonte_destino_id, aplicado, espelhos)

        # 3) Cria as linhas e, com todas criadas, grava as ligações entre elas.
        copiadas = _copiar_linhas(cli, linhas, fonte_destino_id, colunas_a_ligar)
    except Exception as erro:
        raise _desfazer_clone(cli, clone_id, erro) from erro

    return {
        "id": clone_id,
        "data_source_id": fonte_destino_id,
        "titulo": titulo_clone,
        "propriedades": sorted([*schema_clone, *espelhos.values()]) + [nome_title],
        "linhas_copiadas": copiadas,
    }


def _nomear_espelhos(
    cli: NotionClient, fonte_id: str, fonte: dict[str, Any], espelhos: dict[str, str]
) -> None:
    """Dá o nome da origem às colunas espelho, que o Notion cria com nome genérico."""

    nomes: dict[str, dict[str, object]] = {}
    for coluna, espelho in espelhos.items():
        dupla = fonte["properties"][coluna]["relation"]["dual_property"]
        nomes[dupla["synced_property_name"]] = {"name": espelho}
    if nomes:
        cli.atualizar_data_source(fonte_id, propriedades=nomes)


def _desfazer_clone(
    cli: NotionClient, clone_id: str, causa: Exception
) -> ClonagemIncompletaError:
    """Manda o clone incompleto para a lixeira e devolve o erro que conta isso."""

    try:
        cli.excluir_bloco(clone_id)
    except NotionSyncError:
        return ClonagemIncompletaError(clone_id, desfeito=False, causa=causa)
    return ClonagemIncompletaError(clone_id, desfeito=True, causa=causa)


def _ler_linhas(
    cli: NotionClient, fonte_origem_id: str, *, auto_relacoes: list[str], relacoes: str
) -> list[_Linha]:
    """Lê as linhas da origem, separando as ligações entre elas dos demais valores."""

    linhas: list[_Linha] = []
    for linha in cli.consultar_data_source(fonte_origem_id, buscar_todos=True):
        propriedades: dict[str, dict[str, object]] = {}
        ligacoes: dict[str, list[str]] = {}
        for nome, prop in linha.get("properties", {}).items():
            if prop.get("type") == "relation":
                if relacoes == "texto":
                    continue
                if prop.get("has_more"):
                    # A consulta corta a relação em 25 referências: a cópia levaria só elas.
                    ids = ids_da_relacao_completa(cli, linha["id"], str(prop.get("id", "")))
                    prop = {**prop, "relation": [{"id": i} for i in ids]}
                if nome in auto_relacoes:
                    if prop.get("relation"):
                        ligacoes[nome] = [r["id"] for r in prop["relation"]]
                    continue
            valor = _valor_para_copia(prop)
            if valor is not None:
                propriedades[nome] = valor
        linhas.append(_Linha(linha["id"], propriedades, ligacoes))
    return linhas


def _colunas_a_ligar(
    linhas: list[_Linha], auto_relacoes: list[str], espelhos: dict[str, str]
) -> list[str]:
    """Colunas auto-referentes a gravar: de cada par duplo basta uma, o Notion faz a outra.

    Raises:
        RelacaoGrandeDemaisError: Uma linha passa de 100 ligações numa delas.
    """

    def tamanho(linha: _Linha, coluna: str) -> int:
        return len(linha.ligacoes.get(coluna, []))

    def maior(coluna: str) -> int:
        return max((tamanho(linha, coluna) for linha in linhas), default=0)

    # O lado de listas mais curtas: uma tarefa com 150 subtarefas é gravada pelas subtarefas.
    colunas = [
        min(coluna, espelhos.get(coluna, coluna), key=maior)
        for coluna in auto_relacoes
        if coluna not in espelhos.values()
    ]
    for linha in linhas:
        for coluna in colunas:
            if tamanho(linha, coluna) > MAX_ITENS_ARRAY:
                raise RelacaoGrandeDemaisError(linha.id, coluna, tamanho(linha, coluna))
    return colunas


def _copiar_linhas(
    cli: NotionClient, linhas: list[_Linha], fonte_destino_id: str, colunas_a_ligar: list[str]
) -> int:
    """Cria as linhas no clone e depois as liga entre si. Retorna quantas foram criadas.

    Uma ligação para página que não foi copiada (ex.: linha na lixeira) não tem
    par no clone e fica de fora.
    """

    ligadas = {
        chave_de_id(i) for linha in linhas for ids in linha.ligacoes.values() for i in ids
    }
    copias: dict[str, str] = {}
    for linha in linhas:
        chave = chave_de_id(linha.id)
        if linha.propriedades or linha.ligacoes or chave in ligadas:
            copias[chave] = cli.criar_pagina_em_fonte(fonte_destino_id, linha.propriedades)["id"]

    for linha in linhas:
        relacoes: dict[str, dict[str, object]] = {}
        for coluna in colunas_a_ligar:
            chaves = map(chave_de_id, linha.ligacoes.get(coluna, []))
            ids = [{"id": copias[chave]} for chave in chaves if chave in copias]
            if ids:
                relacoes[coluna] = {"relation": ids}
        if relacoes:
            cli.atualizar_pagina(copias[chave_de_id(linha.id)], relacoes)
    return len(copias)


def _pagina_pai(cli: NotionClient, database_id: str) -> str:
    """Descobre a página pai de um database (para criar o clone ao lado)."""

    info = cli.get_data_source(_fonte_unica(cli, database_id)["id"])
    parent = info.get("parent", {})
    pagina = parent.get("page_id")
    if not pagina:
        raise ValueError(
            "Não foi possível resolver a página pai da origem; informe "
            "pagina_destino explicitamente."
        )
    return pagina


def _nome_title(schema: dict[str, Any]) -> str:
    """Nome da propriedade ``title`` no schema (para listar no retorno)."""

    for nome, definicao in schema.items():
        if definicao.get("type") == "title":
            return nome
    return "Name"
