"""Operações sobre databases: linhas, schema, importação, movimento e views."""

from __future__ import annotations

from typing import Any

from felixo_notion_mcp.api.operations.entrada import (
    exigir_confirmacao,
    texto_obrigatorio,
    texto_opcional,
)
from felixo_notion_mcp.api.operations.registro import (
    Contexto,
    Disponibilidade,
    Efeito,
    operacao,
)
from felixo_notion_mcp.core.utils import chave_de_id


def _database_ou_padrao(contexto: Contexto, database_id: str | None) -> str:
    alvo = texto_opcional(database_id) or contexto.database_id
    if not alvo:
        raise ValueError("NOTION_DATABASE_ID não configurado.")
    return alvo


@operacao(Efeito.LEITURA, cli="databases")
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


@operacao(Efeito.LEITURA, cli="linhas", antigo="notion.list_database_rows", essencial=True)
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


@operacao(Efeito.LEITURA, cli="schema", essencial=True)
def schema(contexto: Contexto, database_id: str, so_editaveis: bool = False) -> dict[str, Any]:
    """Descreve as colunas de um database: tipo, opções válidas, calculadas e relações.

    LEIA ISTO antes de escrever num database que você não conhece: o nome da coluna tem de ser
    exato, e a relação de mão única precisa de ``relacionar``. ``so_editaveis`` deixa de fora o
    que o Notion calcula.
    """

    from felixo_notion_mcp.domain import schema as dominio

    descricao = dominio.descrever_database(
        contexto.cliente.get_database(texto_obrigatorio(database_id, "database_id"))
    )
    dados = descricao.para_dict()
    if so_editaveis:
        editaveis = {coluna.nome for coluna in descricao.editaveis}
        dados["colunas"] = [c for c in dados["colunas"] if c["nome"] in editaveis]
    return dados


# Repetir com ``acrescentos`` soma de novo: por isso não leva a anotação de idempotente.
@operacao(Efeito.CRIACAO, cli="editar-linha", essencial=True)
def editar_linha(
    contexto: Contexto,
    page_id: str,
    valores: dict[str, str] | None = None,
    acrescentos: dict[str, str] | None = None,
    estrito: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Edita as colunas de uma linha de qualquer database. Faça ISTO antes de escrever o corpo.

    Args:
        page_id: ID da linha.
        valores: ``coluna -> valor novo``. Listas (multi_select, relação) em CSV; texto vazio
            limpa a coluna. Uma URL do GitHub em "URL de referência" resolve "Projeto".
        acrescentos: ``coluna de texto -> texto`` a somar ao fim do que já está lá.
        estrito: Recusa URL, projeto ou título fora do padrão antes de gravar.
        dry_run: Só mostra o plano.

    Returns:
        Um dict com ``id`` e ``atualizadas`` (coluna -> tipo da coluna gravada). Para ver o
        valor como ficou, leia a linha com ``conteudo``.
    """

    from felixo_notion_mcp.services import linhas as svc

    return svc.editar_linha(
        texto_obrigatorio(page_id, "page_id"),
        valores or {},
        acrescentos or {},
        estrito=estrito,
        dry_run=dry_run,
        cliente=contexto.cliente,
    )


@operacao(Efeito.ALTERACAO, cli="relacionar", essencial=True)
def relacionar(
    contexto: Contexto, page_a: str, page_b: str, coluna: str, desfazer: bool = False
) -> dict[str, Any]:
    """Liga duas linhas por uma coluna de relação, NOS DOIS SENTIDOS.

    Pela API, a relação de mão única só aparece no lado gravado; esta operação descobre isso e
    grava as duas pontas, sem tirar as ligações que já existem. ``desfazer`` remove a ligação.
    """

    from felixo_notion_mcp.services import relacoes as svc

    origem = texto_obrigatorio(page_a, "page_a")
    destino = texto_obrigatorio(page_b, "page_b")
    if chave_de_id(origem) == chave_de_id(destino):
        raise ValueError("page_a e page_b são a mesma página — nada a relacionar.")
    return svc.relacionar(
        origem,
        destino,
        texto_obrigatorio(coluna, "coluna"),
        desfazer=desfazer,
        cliente=contexto.cliente,
    )


@operacao(Efeito.LEITURA, cli="exemplo")
def exemplo(contexto: Contexto, n: int = 3, database_id: str | None = None) -> dict[str, Any]:
    """Traz de 2 a 4 linhas de um database (o de tarefas, se omitido) com colunas e corpo.

    Serve para ver o padrão de preenchimento antes de criar uma linha.
    """

    from felixo_notion_mcp.services import conteudo as svc

    if not 2 <= n <= 4:
        raise ValueError("'--n' deve estar entre 2 e 4.")
    alvo = _database_ou_padrao(contexto, database_id)
    linhas = svc.listar_linhas(alvo, cliente=contexto.cliente)
    exemplos = []
    for linha in linhas[:n]:
        pagina = svc.ler_pagina_ou_database(linha["id"], cliente=contexto.cliente)
        exemplos.append(
            {**pagina, "titulo": linha.get("titulo", ""), "url": linha.get("url", "")}
        )
    return {
        "database_id": alvo,
        "quantidade_solicitada": n,
        "quantidade_retornada": len(exemplos),
        "total_linhas": len(linhas),
        "exemplos": exemplos,
    }


@operacao(Efeito.ALTERACAO, cli="garantir-coluna")
def garantir_coluna(
    contexto: Contexto,
    database_id: str,
    nome_coluna: str,
    tipo: str,
    opcoes: list[str] | None = None,
    relacionar_com: str | None = None,
) -> dict[str, Any]:
    """Acrescenta uma coluna a um database, se ela ainda não existir. Não apaga nada.

    Args:
        database_id: ID do database.
        nome_coluna: Nome da coluna.
        tipo: titulo, texto, numero, data, select, multi_select, checkbox, email, url,
            telefone, pessoas, arquivos ou relacao.
        opcoes: Opções iniciais de select e multi_select.
        relacionar_com: Database alvo, obrigatório no tipo ``relacao``. O Notion cria a coluna
            espelho lá.
    """

    from felixo_notion_mcp.domain import properties as p
    from felixo_notion_mcp.services import schema as svc

    db = texto_obrigatorio(database_id, "database_id")
    coluna = texto_obrigatorio(nome_coluna, "nome_coluna")
    definicao = p.schema_propriedade(
        tipo, relacionar_com=texto_opcional(relacionar_com), opcoes=opcoes or []
    )
    criada = svc.garantir_coluna(db, coluna, definicao, cliente=contexto.cliente)
    return {"database_id": db, "coluna": coluna, "tipo": tipo, "criada": criada}


@operacao(Efeito.ALTERACAO, cli="renomear-coluna")
def renomear_coluna(
    contexto: Contexto, database_id: str, nome_atual: str, novo_nome: str
) -> dict[str, Any]:
    """Renomeia uma coluna de um database, sem tocar no tipo, nas opções nem nas linhas."""

    from felixo_notion_mcp.services import schema as svc

    db = texto_obrigatorio(database_id, "database_id")
    atual = texto_obrigatorio(nome_atual, "nome_atual")
    novo = texto_obrigatorio(novo_nome, "novo_nome")
    svc.renomear_coluna(db, atual, novo, cliente=contexto.cliente)
    return {"database_id": db, "coluna_antiga": atual, "coluna_nova": novo}


@operacao(Efeito.DESTRUTIVA, cli="remover-coluna")
def remover_coluna(
    contexto: Contexto, database_id: str, coluna: str, confirmar: bool = False
) -> dict[str, Any]:
    """Remove uma coluna de um database, com os valores dela em TODAS as linhas.

    Não há como desfazer pela API. A coluna de título é recusada. Sem ``confirmar``, nada muda.
    """

    from felixo_notion_mcp.services import schema as svc

    db = texto_obrigatorio(database_id, "database_id")
    nome = texto_obrigatorio(coluna, "coluna")
    exigir_confirmacao(confirmar, f"Isto apaga a coluna '{nome}' e os valores dela.")
    return svc.remover_coluna(db, nome, cliente=contexto.cliente)


@operacao(Efeito.ALTERACAO, cli="renomear-database")
def renomear_database(contexto: Contexto, database_id: str, novo_titulo: str) -> dict[str, Any]:
    """Troca o título de um database."""

    db = texto_obrigatorio(database_id, "database_id")
    titulo = texto_obrigatorio(novo_titulo, "novo_titulo")
    contexto.cliente.renomear_database(db, titulo)
    return {"id": db, "titulo": titulo}


@operacao(Efeito.ALTERACAO, cli="normalizar-nomes")
def normalizar_nomes(
    contexto: Contexto, database_id: str | None = None, dry_run: bool = True
) -> dict[str, Any]:
    """Renomeia colunas e opções de um database (o de tarefas, se omitido) para nomes claros.

    ``dry_run`` (padrão) só mostra o plano.
    """

    from felixo_notion_mcp.services import normalizacao as svc

    return svc.normalizar_nomes(
        _database_ou_padrao(contexto, database_id), aplicar=not dry_run, cliente=contexto.cliente
    )


AVISO_MODELOS = (
    "A API do Notion lista e preenche modelos, mas não cria modelo nem escolhe o padrão: "
    "crie modelos em branco pela interface (Novo modelo, sem digitar nada) e defina o "
    "padrão por lá."
)


@operacao(Efeito.LEITURA, cli="modelos listar")
def modelos_listar(
    contexto: Contexto, database_id: str, fonte: str | None = None
) -> dict[str, Any]:
    """Lista os modelos nativos (templates) de um database.

    ``fonte`` é o data source, para o database que tem mais de um.
    """

    from felixo_notion_mcp.services import modelos as svc

    db = texto_obrigatorio(database_id, "database_id")
    modelos = svc.listar_modelos(
        db, data_source_id=texto_opcional(fonte), cliente=contexto.cliente
    )
    return {
        "database_id": db,
        "total": len(modelos),
        "modelos": [modelo.para_dict() for modelo in modelos],
        "aviso": AVISO_MODELOS,
    }


@operacao(Efeito.ALTERACAO, cli="modelos preencher", disponibilidade=Disponibilidade.LOCAL)
def modelos_preencher(
    contexto: Contexto,
    database_id: str,
    manifesto: str,
    fonte: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Preenche os modelos vazios de um database com nome, colunas e corpo.

    ``manifesto`` é um JSON local: lista de ``{"nome", "arquivo" (Markdown) ou "copiar_de" (página
    de origem), "propriedades"}``. Modelo já preenchido fica como está. ``dry_run`` só mostra
    qual receberia cada item.
    """

    from pathlib import Path

    from felixo_notion_mcp.services import modelos as svc

    db = texto_obrigatorio(database_id, "database_id")
    resultado = svc.preencher_modelos(
        db,
        svc.carregar_manifesto(Path(texto_obrigatorio(manifesto, "manifesto"))),
        data_source_id=texto_opcional(fonte),
        dry_run=dry_run,
        cliente=contexto.cliente,
    )
    return {"database_id": db, **resultado.para_dict(), "aviso": AVISO_MODELOS}


@operacao(Efeito.CRIACAO, cli="clonar-database", antigo="notion.clone_database")
def clonar_database(
    contexto: Contexto,
    database_id: str,
    titulo: str | None = None,
    pagina_destino: str | None = None,
    com_linhas: bool = False,
    relacoes: str = "auto-novo",
) -> dict[str, Any]:
    """Clona um database com todas as colunas, sem vínculo com a origem.

    Relações que a origem fazia consigo mesma viram auto-relações do clone; as de outros
    databases são preservadas. Se falhar no meio, o clone incompleto vai para a lixeira.

    Args:
        database_id: ID do database de origem.
        titulo: Título do clone (padrão: ``"<origem> (cópia)"``).
        pagina_destino: Página onde criar o clone (padrão: a pai da origem).
        com_linhas: Copia também as linhas, com as ligações entre elas.
        relacoes: ``"auto-novo"`` (padrão) ou ``"texto"`` (relações viram texto).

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
    """Cria um database numa página, com colunas tipadas.

    Args:
        pagina_id: Página que recebe o database.
        titulo: Título do database.
        propriedades: ``coluna -> tipo`` (titulo, texto, numero, data, select, multi_select,
            checkbox, email, url, telefone, pessoas, arquivos; ``select:A,B`` já cria opções).
            Sem coluna 'titulo', a coluna "Nome" é criada.
        is_inline: Cria embutido no corpo da página.
        icone: Emoji usado como ícone.
        descricao: Descrição do database.
        prefixo_id: Cria a coluna "ID" (unique_id) com este prefixo, único no workspace.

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


@operacao(
    Efeito.CRIACAO, cli="importar-planilha", antigo="notion.import_spreadsheet",
    disponibilidade=Disponibilidade.LOCAL,
)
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

    Repetir atualiza em vez de duplicar: cada linha é achada pela coluna "Origem" (arquivo:linha)
    ou pela ``chave``.

    Args:
        database_id: Database de destino.
        caminho: Arquivo .xlsx ou .csv local.
        aba: Aba do .xlsx (padrão: a ativa).
        coluna_titulo: Coluna que vira o título da linha (padrão: a primeira).
        tipos: ``coluna -> tipo`` (numero, data, select, checkbox, email, url, telefone;
            padrão: texto). Números e datas aceitam o formato brasileiro; valor inválido vai
            para "Observações".
        renomear: ``coluna -> nome da propriedade`` no Notion.
        chave: Coluna que identifica a linha no lugar do número dela, para planilha que muda
            de ordem.
        dry_run: Só simula.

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
    """Move um database inteiro para outra página."""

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
    """Ordena uma view de database por uma propriedade e confere por releitura.

    Substitui a ordenação anterior. Sem ``view_id``, usa a primeira view do ``tipo`` (``table``,
    ``board``, ``list``...) no database, ou a de ``nome``. ``direcao``: ``desc`` ou ``asc``.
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
