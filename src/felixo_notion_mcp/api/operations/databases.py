"""Operações sobre databases: linhas, schema, importação, movimento e views."""

from __future__ import annotations

from typing import Any

from felixo_notion_mcp.api.operations.entrada import texto_obrigatorio, texto_opcional
from felixo_notion_mcp.api.operations.registro import Contexto, Efeito, operacao


@operacao(Efeito.LEITURA, cli="databases", mcp=False)
def databases(contexto: Contexto, query: str | None = None) -> list[dict[str, Any]]:
    """Lista os databases visíveis à integração, na ordem do Notion."""

    from felixo_notion_mcp.services import exploracao as svc

    return svc.listar_databases(texto_opcional(query), cliente=contexto.cliente)


@operacao(Efeito.LEITURA, cli=None, mcp=False)
def explorar(contexto: Contexto, database_id: str) -> dict[str, Any]:
    """Colunas e linhas de um database qualquer, com todo valor como texto."""

    from felixo_notion_mcp.services import exploracao as svc

    return svc.descrever_database(
        texto_obrigatorio(database_id, "database_id"), cliente=contexto.cliente
    )


@operacao(Efeito.LEITURA, cli="linhas", antigo="notion.list_database_rows")
def linhas(contexto: Contexto, database_id: str, completo: bool = False) -> dict[str, Any]:
    """Lista as linhas (páginas) de um database. Use quando ``conteudo`` disser que o ID é um.

    Args:
        database_id: ID do database.
        completo: Traz também as propriedades preenchidas de cada linha.

    Returns:
        Um dict com ``id`` e ``linhas`` (cada uma com id, titulo e url). A lista vem vazia se
        o database não tiver data source acessível à integração.
    """

    from felixo_notion_mcp.services import conteudo as svc

    database_id_normalizado = texto_obrigatorio(database_id, "database_id")
    linhas = svc.listar_linhas(
        database_id_normalizado, propriedades=completo, cliente=contexto.cliente
    )
    return {"id": database_id_normalizado, "linhas": linhas}


@operacao(Efeito.CRIACAO, cli="clonar-database", antigo="notion.clone_database")
def clonar_database(
    contexto: Contexto,
    database_id: str,
    titulo: str | None = None,
    pagina_destino: str | None = None,
    com_linhas: bool = False,
    relacoes: str = "auto-novo",
) -> dict[str, Any]:
    """Clona um database com todas as propriedades, sem vinculo com a origem.

    Ferramenta de escrita (write) — requer confirmacao do usuario. Replica o
    schema completo (status, select, relacoes) num database novo. Relacoes que a
    origem fazia consigo mesma viram auto-relacoes do clone; relacoes para outros
    databases sao preservadas. Opcionalmente copia as linhas, com as ligacoes entre
    elas. Se falhar no meio, o clone incompleto vai para a lixeira.

    Args:
        database_id: ID do database de origem.
        titulo: Titulo do clone (padrao: ``"<origem> (copia)"``).
        pagina_destino: ID da pagina onde criar o clone (padrao: a pai da origem).
        com_linhas: Quando verdadeiro, copia tambem as linhas da origem.
        relacoes: ``"auto-novo"`` (padrao) ou ``"texto"`` (relacoes viram texto).

    Returns:
        Um dict com ``id``, ``data_source_id``, ``titulo``, ``propriedades`` e
        ``linhas_copiadas``.
    """

    from felixo_notion_mcp.services import clonagem as svc

    database_id_normalizado = texto_obrigatorio(database_id, "database_id")
    return svc.clonar_database(
        database_id_normalizado,
        titulo=(titulo or "").strip() or None,
        pagina_destino=(pagina_destino or "").strip() or None,
        com_linhas=com_linhas,
        relacoes=relacoes,
        cliente=contexto.cliente,
    )


@operacao(Efeito.CRIACAO, cli="criar-database", antigo="notion.create_database")
def criar_database(
    contexto: Contexto,
    pagina_id: str,
    titulo: str,
    propriedades: dict[str, str] | None = None,
    is_inline: bool = False,
    icone: str | None = None,
    descricao: str | None = None,
    prefixo_id: str | None = None,
) -> dict[str, Any]:
    """Cria um database numa pagina, com schema tipado.

    Ferramenta de escrita (write) — requer confirmacao do usuario.

    Args:
        pagina_id: ID da pagina que recebe o database.
        titulo: Titulo do database.
        propriedades: Mapeamento ``coluna -> tipo`` (titulo, texto, numero,
            data, select, multi_select, checkbox, email, url, telefone,
            pessoas, arquivos). Sem coluna 'titulo', uma propriedade "Nome"
            e criada automaticamente.
        is_inline: Cria embutido no corpo da pagina.
        icone: Emoji usado como icone.
        descricao: Descricao do database.
        prefixo_id: Cria propriedade "ID" (unique_id) com este prefixo —
            o prefixo e unico por workspace.

    Returns:
        Um dict com ``id``, ``titulo``, ``url`` e ``propriedades``.
    """

    from felixo_notion_mcp.domain import properties as starter_properties

    pagina = texto_obrigatorio(pagina_id, "pagina_id")
    titulo_normalizado = texto_obrigatorio(titulo, "titulo")
    schema: dict[str, dict[str, object]] = {}
    for nome, tipo in (propriedades or {}).items():
        schema[nome] = starter_properties.schema_propriedade(tipo)
    if not any("title" in fragmento for fragmento in schema.values()):
        schema["Nome"] = starter_properties.schema_propriedade("titulo")
    resultado = contexto.cliente.criar_database(
        pagina,
        titulo_normalizado,
        schema,
        is_inline=is_inline,
        icone=texto_opcional(icone),
        descricao=texto_opcional(descricao),
        prefixo_id=texto_opcional(prefixo_id),
    )
    return {
        "id": resultado.get("id", ""),
        "titulo": titulo_normalizado,
        "url": resultado.get("url"),
        "propriedades": sorted(schema),
    }


@operacao(Efeito.CRIACAO, cli="importar-planilha", antigo="notion.import_spreadsheet")
def importar_planilha(
    contexto: Contexto,
    database_id: str,
    caminho: str,
    aba: str | None = None,
    coluna_titulo: str | None = None,
    tipos: dict[str, str] | None = None,
    renomear: dict[str, str] | None = None,
    chave: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Importa uma planilha local (.xlsx/.csv) para um database do Notion.

    Ferramenta de escrita — requer confirmação do usuário. O import é idempotente: cada linha
    faz upsert pela propriedade "Origem" (arquivo:linha) ou pela ``chave``, então reexecutar
    atualiza em vez de duplicar.

    Args:
        database_id: Database de destino.
        caminho: Arquivo .xlsx (requer openpyxl) ou .csv local.
        aba: Aba do .xlsx (padrao: a ativa).
        coluna_titulo: Coluna usada como titulo da linha (padrao: a primeira).
        tipos: Mapeamento ``coluna -> tipo`` (numero, data, select, checkbox,
            email, url, telefone; padrao: texto). Numeros e datas aceitam o
            formato brasileiro; valores invalidos vao para "Observações".
        renomear: Mapeamento ``coluna -> nome da propriedade`` no Notion.
        chave: Coluna que identifica a linha, no lugar do número dela: use quando a planilha
            pode ser reordenada.
        dry_run: Só simula, sem gravar.

    Returns:
        Um dict com ``criados``, ``atualizados``, ``erros``, ``itens_processados``,
        ``falhas`` (o motivo de cada erro), ``conflitos`` e ``simulado``.
    """

    from felixo_notion_mcp.services import ingestao as svc

    db = texto_obrigatorio(database_id, "database_id")
    arquivo = texto_obrigatorio(caminho, "caminho")
    fonte = svc.FontePlanilha(
        arquivo,
        aba=texto_opcional(aba),
        coluna_titulo=texto_opcional(coluna_titulo),
        tipos=tipos or {},
        renomear=renomear or {},
        chave=texto_opcional(chave),
    )
    resultado = svc.ingerir(fonte, client=contexto.cliente, database_id=db, simular=dry_run)
    return {
        "database_id": db,
        "arquivo": arquivo,
        "criados": resultado.criados,
        "atualizados": resultado.atualizados,
        "erros": resultado.erros,
        "itens_processados": resultado.itens_processados,
        "falhas": resultado.falhas,
        "conflitos": resultado.conflitos,
        "simulado": resultado.simulado,
    }


@operacao(Efeito.ALTERACAO, cli="mover-database", antigo="notion.move_database")
def mover_database(contexto: Contexto, database_id: str, novo_pai_id: str) -> dict[str, Any]:
    """Move (re-parenteia) um database inteiro para outra pagina.

    Ferramenta de escrita idempotente — requer confirmacao do usuario.

    Args:
        database_id: ID do database a mover.
        novo_pai_id: ID da pagina que recebera o database.

    Returns:
        Um dict com ``id`` e ``novo_pai``.
    """

    db = texto_obrigatorio(database_id, "database_id")
    destino = texto_obrigatorio(novo_pai_id, "novo_pai_id")
    contexto.cliente.mover_database(db, destino)
    return {"id": db, "novo_pai": destino}


@operacao(Efeito.ALTERACAO, cli="ordenar-view", antigo="notion.sort_view")
def ordenar_view(
    contexto: Contexto,
    database_id: str,
    propriedade: str,
    direcao: str = "desc",
    view_id: str | None = None,
    nome: str | None = None,
    tipo: str = "table",
) -> dict[str, Any]:
    """Ordena uma view de database por uma propriedade (Views API) e confere por releitura.

    Ferramenta de escrita idempotente — requer confirmação do usuário. Substitui a
    ordenação anterior. Sem ``view_id``, usa a primeira view do ``tipo`` (``table``,
    ``board``, ``list``...) no database, ou a de ``nome``.
    ``direcao``: ``desc``/``decrescente`` ou ``asc``/``crescente``.
    """

    from felixo_notion_mcp.services import views as svc

    return svc.ordenar_view(
        texto_obrigatorio(database_id, "database_id"),
        texto_obrigatorio(propriedade, "propriedade"),
        direcao,
        view_id=texto_opcional(view_id),
        tipo=tipo,
        nome=texto_opcional(nome),
        cliente=contexto.cliente,
    ).para_dict()
