from __future__ import annotations

import json

import pytest
import requests
import responses
from tests.notion_falso import simular_database, url_das_linhas

from felixo_notion_mcp import NotionClient
from felixo_notion_mcp.core.avisos import coletar_avisos
from felixo_notion_mcp.core.constants import NOTION_BASE_URL, NOTION_TOKEN_ENV
from felixo_notion_mcp.core.exceptions import (
    FonteDeDadosIndefinidaError,
    NotionConfigurationError,
    NotionConnectionError,
    NotionHTTPError,
    NotionInvalidResponseError,
)
from felixo_notion_mcp.services import inventario_github, schema

TOKEN = "ntn_test_token"


def criar_client() -> NotionClient:
    return NotionClient(token=TOKEN, max_retries=0)


# -- Resolução de token ----------------------------------------------------


def test_token_explicito_e_usado():
    client = NotionClient(token=TOKEN)
    assert client._headers()["Authorization"] == f"Bearer {TOKEN}"


def test_token_do_ambiente(monkeypatch):
    monkeypatch.setenv(NOTION_TOKEN_ENV, TOKEN)
    client = NotionClient()
    assert client._headers()["Authorization"] == f"Bearer {TOKEN}"


def test_token_ausente_levanta(monkeypatch):
    monkeypatch.delenv(NOTION_TOKEN_ENV, raising=False)
    with pytest.raises(NotionConfigurationError):
        NotionClient()


def test_token_malformado_levanta():
    with pytest.raises(NotionConfigurationError):
        NotionClient(token="secret_sem_prefixo")


def test_identificador_vazio_levanta():
    client = criar_client()
    with pytest.raises(NotionConfigurationError):
        client.get_database("   ")


# -- Comportamento HTTP ----------------------------------------------------


@responses.activate
def test_get_database_ok():
    colunas = {"Nome": {"type": "title", "title": {}}}
    simular_database("db123", {"title": [{"plain_text": "Livros"}], "properties": colunas})
    client = criar_client()
    data = client.get_database("db123")
    # As colunas são da fonte; o resto, do database.
    assert (data["id"], data["object"], data["properties"]) == ("db123", "database", colunas)
    assert data["title"] == [{"plain_text": "Livros"}]
    assert {c.request.headers["Notion-Version"] for c in responses.calls} == {"2025-09-03"}


@responses.activate
def test_database_sem_titulo_continua_sem_titulo():
    fontes = [{"id": "ds1", "name": "New database"}]
    corpo = {"id": "db1", "title": [{"plain_text": "New database"}], "data_sources": fontes}
    responses.add(responses.GET, f"{NOTION_BASE_URL}/databases/db1", json=corpo)
    responses.add(
        responses.GET, f"{NOTION_BASE_URL}/data_sources/ds1", json={"title": [], "properties": {}}
    )
    assert criar_client().get_database("db1")["title"] == []


@responses.activate
def test_obter_pagina_ok():
    responses.add(
        responses.GET,
        f"{NOTION_BASE_URL}/pages/page1",
        json={"id": "page1", "properties": {"Nome": {"type": "title", "title": []}}},
        status=200,
    )
    client = criar_client()
    data = client.obter_pagina("page1")
    assert data["id"] == "page1"
    assert data["properties"]["Nome"]["type"] == "title"


@responses.activate
def test_criar_pagina_envia_payload_esperado():
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/pages",
        json={
            "object": "page",
            "id": "page1",
            "parent": {
                "type": "data_source_id",
                "data_source_id": "ds-db123",
                "database_id": "db123",
            },
        },
        status=200,
    )
    simular_database("db123")
    client = criar_client()
    criada = client.criar_pagina("db123", {"Nome": {"title": [{"text": {"content": "Oi"}}]}})
    body = responses.calls[1].request.body
    assert b'"data_source_id": "ds-db123"' in body
    assert b'"Nome"' in body
    # Quem usa a biblioteca fala em databases: o pai da linha é o database.
    assert criada["parent"] == {
        "type": "database_id",
        "database_id": "db123",
        "data_source_id": "ds-db123",
    }


@responses.activate
def test_criar_subpagina_envia_parent_page_e_titulo():
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/pages",
        json={"id": "sub1"},
        status=200,
    )
    client = criar_client()
    bloco = {"type": "paragraph", "paragraph": {"rich_text": []}}
    resposta = client.criar_subpagina("pai123", "README", blocos=[bloco])
    assert resposta["id"] == "sub1"
    body = responses.calls[0].request.body
    assert b'"page_id": "pai123"' in body
    assert b'"README"' in body
    assert b'"children"' in body


@responses.activate
def test_criar_subpagina_quebra_blocos_em_lotes_de_100():
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/pages",
        json={"id": "sub1"},
        status=200,
    )
    responses.add(
        responses.PATCH,
        f"{NOTION_BASE_URL}/blocks/sub1/children",
        json={"results": []},
        status=200,
    )
    client = criar_client()
    blocos = [
        {"type": "paragraph", "paragraph": {"rich_text": []}} for _ in range(150)
    ]
    client.criar_subpagina("pai123", "README", blocos=blocos)
    # 1 criação (100 blocos) + 1 anexação (50 restantes).
    assert len(responses.calls) == 2
    assert responses.calls[1].request.url.endswith("/blocks/sub1/children")


def test_criar_subpagina_exige_titulo():
    client = criar_client()
    with pytest.raises(NotionConfigurationError):
        client.criar_subpagina("pai123", "   ")


@responses.activate
def test_atualizar_database_envia_payload_e_invalida_cache():
    simular_database("db123", {"properties": {"Status": {"type": "status"}}})
    simular_database("db123", {"properties": {"Etapa": {"type": "status"}}})
    # O título é do database; as colunas, da fonte.
    responses.add(
        responses.PATCH,
        f"{NOTION_BASE_URL}/databases/db123",
        json={"object": "database", "id": "db123", "title": [{"plain_text": "Tarefas"}]},
    )
    responses.add(
        responses.PATCH,
        f"{NOTION_BASE_URL}/data_sources/ds-db123",
        json={
            "object": "data_source",
            "id": "ds-db123",
            "parent": {"type": "database_id", "database_id": "db123"},
            "properties": {"Etapa": {"type": "status"}},
        },
    )

    client = NotionClient(token=TOKEN)
    assert "Status" in client.get_database("db123")["properties"]
    atualizado = client.atualizar_database(
        "db123",
        titulo="Tarefas",
        propriedades={"Status": {"name": "Etapa"}},
    )
    assert (atualizado["object"], atualizado["id"]) == ("database", "db123")
    assert atualizado["title"] == [{"plain_text": "Tarefas"}]
    assert "Etapa" in atualizado["properties"]
    assert "Etapa" in client.get_database("db123")["properties"]

    corpos = {
        c.request.path_url.removeprefix("/v1"): json.loads(c.request.body)
        for c in responses.calls
        if c.request.method == "PATCH"
    }
    assert corpos == {
        "/databases/db123": {"title": [{"type": "text", "text": {"content": "Tarefas"}}]},
        "/data_sources/ds-db123": {"properties": {"Status": {"name": "Etapa"}}},
    }


@responses.activate
def test_relacao_aponta_para_a_fonte_do_database_alvo():
    simular_database("alvo")
    responses.add(responses.POST, f"{NOTION_BASE_URL}/databases", json={"id": "db1"})
    relacao = {"relation": {"database_id": "alvo", "type": "dual_property", "dual_property": {}}}

    criar_client().criar_database("page1", "Projetos", {"Nome": {"title": {}}, "Area": relacao})

    corpo = json.loads(responses.calls[1].request.body)
    assert "properties" not in corpo
    assert corpo["initial_data_source"]["properties"] == {
        "Nome": {"title": {}},
        "Area": {
            "relation": {
                "data_source_id": "ds-alvo",
                "type": "dual_property",
                "dual_property": {},
            }
        },
    }


@responses.activate
@pytest.mark.parametrize("fontes", [[], [{"id": "a", "name": "A"}, {"id": "b", "name": "B"}]])
def test_database_sem_fonte_unica_e_recusado(fontes):
    corpo = {"id": "db1", "data_sources": fontes}
    responses.add(responses.GET, f"{NOTION_BASE_URL}/databases/db1", json=corpo)
    for chamar in (
        lambda c: c.get_database("db1"),
        lambda c: c.criar_pagina("db1", {}),
        lambda c: c.consultar_database("db1"),
        lambda c: c.atualizar_database("db1", propriedades={"A": None}),
    ):
        with pytest.raises(FonteDeDadosIndefinidaError) as erro:
            chamar(criar_client())
        assert erro.value.fontes == [(f["id"], f["name"]) for f in fontes]


@responses.activate
@pytest.mark.parametrize("fontes", [[], [{"id": "a", "name": "A"}, {"id": "b", "name": "B"}]])
@pytest.mark.parametrize(
    "mudar",
    [
        lambda c: schema.garantir_coluna("db1", "Nota", {"number": {}}, cliente=c),
        lambda c: schema.renomear_coluna("db1", "Nota", "Valor", cliente=c),
        lambda c: schema.remover_coluna("db1", "Nota", cliente=c),
        lambda c: inventario_github.garantir_coluna_hash("db1", cliente=c),
    ],
    ids=["garantir", "renomear", "remover", "hash"],
)
def test_mudar_coluna_nao_escolhe_a_fonte_sozinho(mudar, fontes):
    corpo = {"id": "db1", "data_sources": fontes}
    responses.add(responses.GET, f"{NOTION_BASE_URL}/databases/db1", json=corpo)

    with pytest.raises(FonteDeDadosIndefinidaError):
        mudar(criar_client())

    assert {c.request.method for c in responses.calls} == {"GET"}


@responses.activate
def test_coluna_de_relacao_nao_escolhe_a_fonte_do_alvo_sozinha():
    simular_database("db1")
    alvo = {"id": "alvo", "data_sources": [{"id": "a"}, {"id": "b"}]}
    responses.add(responses.GET, f"{NOTION_BASE_URL}/databases/alvo", json=alvo)
    relacao = {"relation": {"database_id": "alvo", "dual_property": {}}}

    with pytest.raises(FonteDeDadosIndefinidaError, match="alvo"):
        schema.garantir_coluna("db1", "Area", relacao, cliente=criar_client())


def test_versao_antiga_da_api_e_recusada_com_o_motivo():
    with pytest.raises(NotionConfigurationError, match="2022-06-28.*2025-09-03"):
        NotionClient(token=TOKEN, version="2022-06-28")
    assert NotionClient(token=TOKEN, version="2026-03-11")


@responses.activate
def test_consulta_acima_do_limite_da_api_avisa_que_foi_cortada():
    fim = {"type": "incomplete", "incomplete_reason": "query_result_limit_reached"}
    url = f"{NOTION_BASE_URL}/data_sources/ds1/query"
    paginas = [
        {"results": [{"id": "a"}], "has_more": True, "next_cursor": "c", "request_status": fim},
        {"results": [{"id": "b"}], "has_more": False, "request_status": fim},
    ]
    for pagina in paginas:
        responses.add(responses.POST, url, json=pagina)
    completa = {"results": [], "has_more": False, "request_status": {"type": "complete"}}
    responses.add(responses.POST, url, json=completa)

    with coletar_avisos() as avisos:
        assert len(criar_client().consultar_data_source("ds1", buscar_todos=True)) == 2
    (aviso,) = avisos
    assert "ds1" in aviso and "10.000" in aviso

    with coletar_avisos() as avisos:
        criar_client().consultar_data_source("ds1", buscar_todos=True)
    assert avisos == []


@responses.activate
def test_buscar_devolve_databases_e_nao_fontes():
    def fonte(id_, database, nome):
        return {
            "object": "data_source",
            "id": id_,
            "title": [{"plain_text": nome}],
            "url": f"https://notion.so/{database}",
            "parent": {"type": "database_id", "database_id": database},
            "database_parent": {"type": "page_id", "page_id": "pai"},
            "properties": {"Nome": {"type": "title"}},
        }

    linha = {"type": "data_source_id", "data_source_id": "ds1", "database_id": "db1"}
    pagina = {"object": "page", "id": "p1", "parent": linha}
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/search",
        json={
            "results": [fonte("ds1", "db1", "A"), pagina, fonte("ds2", "db1", "B")],
            "has_more": False,
        },
    )

    itens = criar_client().buscar(filtro={"property": "object", "value": "database"})

    assert json.loads(responses.calls[0].request.body)["filter"] == {
        "property": "object",
        "value": "data_source",
    }
    assert itens == [
        {
            "object": "database",
            "id": "db1",
            "title": [{"plain_text": "A"}],
            "url": "https://notion.so/db1",
            "parent": {"type": "page_id", "page_id": "pai"},
            "properties": {"Nome": {"type": "title"}},
            "data_sources": [{"id": "ds1", "name": "A"}, {"id": "ds2", "name": "B"}],
        },
        {"object": "page", "id": "p1", "parent": {**linha, "type": "database_id"}},
    ]


def test_atualizar_database_exige_campo():
    with pytest.raises(ValueError, match="titulo ou propriedades"):
        criar_client().atualizar_database("db123")


@responses.activate
def test_erro_http_levanta_notion_http_error():
    responses.add(
        responses.GET,
        f"{NOTION_BASE_URL}/databases/db123",
        json={"message": "not found"},
        status=404,
    )
    client = criar_client()
    with pytest.raises(NotionHTTPError) as exc_info:
        client.get_database("db123")
    assert exc_info.value.status_code == 404


@responses.activate
def test_erro_de_conexao_levanta():
    responses.add(
        responses.GET,
        f"{NOTION_BASE_URL}/databases/db123",
        body=requests.exceptions.ConnectionError("boom"),
    )
    client = criar_client()
    with pytest.raises(NotionConnectionError):
        client.get_database("db123")


@responses.activate
def test_json_invalido_levanta():
    responses.add(
        responses.GET,
        f"{NOTION_BASE_URL}/databases/db123",
        body="nao-json",
        status=200,
        content_type="text/plain",
    )
    client = criar_client()
    with pytest.raises(NotionInvalidResponseError):
        client.get_database("db123")


# -- Paginação -------------------------------------------------------------


@responses.activate
def test_consultar_database_buscar_todos_percorre_paginas():
    simular_database("db123")
    responses.add(
        responses.POST,
        url_das_linhas("db123"),
        json={"results": [{"id": "a"}], "has_more": True, "next_cursor": "c1"},
        status=200,
    )
    responses.add(
        responses.POST,
        url_das_linhas("db123"),
        json={"results": [{"id": "b"}], "has_more": False},
        status=200,
    )
    client = criar_client()
    linhas = client.consultar_database("db123", buscar_todos=True)
    assert [linha["id"] for linha in linhas] == ["a", "b"]


def test_consultar_database_rejeita_page_size_invalido():
    client = criar_client()
    with pytest.raises(ValueError):
        client.consultar_database("db123", page_size=0)


# -- Busca -----------------------------------------------------------------


@responses.activate
def test_buscar_buscar_todos_percorre_paginas():
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/search",
        json={"results": [{"id": "a"}], "has_more": True, "next_cursor": "c1"},
        status=200,
    )
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/search",
        json={"results": [{"id": "b"}], "has_more": False},
        status=200,
    )
    client = criar_client()
    itens = client.buscar(buscar_todos=True)
    assert [item["id"] for item in itens] == ["a", "b"]


@responses.activate
def test_buscar_inclui_query_no_payload():
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/search",
        json={"results": [], "has_more": False},
        status=200,
    )
    client = criar_client()
    client.buscar(query="Tarefas")
    assert b'"query": "Tarefas"' in responses.calls[0].request.body


def test_buscar_rejeita_page_size_invalido():
    client = criar_client()
    with pytest.raises(ValueError):
        client.buscar(page_size=0)


# -- Re-parent e upload (novas primitivas) ---------------------------------


@responses.activate
def test_mover_pagina_envia_novo_parent():
    # O PATCH com parent é ignorado pelo Notion (medido em 2026-09-27); o
    # movimento vai pelo POST /move e é conferido na releitura.
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/pages/pag1/move",
        json={"id": "pag1"},
        status=200,
    )
    responses.add(
        responses.GET,
        f"{NOTION_BASE_URL}/pages/pag1",
        json={"id": "pag1", "parent": {"type": "page_id", "page_id": "destino1"}},
    )
    client = criar_client()
    client.mover_pagina("pag1", "destino1")
    corpo = responses.calls[0].request.body
    assert b'"parent"' in corpo
    assert b'"page_id"' in corpo
    assert b"destino1" in corpo


@responses.activate
def test_mover_pagina_aceita_database_como_pai():
    responses.add(
        responses.GET,
        f"{NOTION_BASE_URL}/databases/db1",
        json={"id": "db1", "data_sources": [{"id": "ds1", "name": "Fonte"}]},
    )
    responses.add(
        responses.POST, f"{NOTION_BASE_URL}/pages/pag1/move", json={"id": "pag1"}, status=200
    )
    responses.add(
        responses.GET,
        f"{NOTION_BASE_URL}/pages/pag1",
        json={"id": "pag1", "parent": {"type": "database_id", "database_id": "db1"}},
    )
    client = criar_client()
    client.mover_pagina("pag1", "db1", tipo_pai="database_id")
    assert b'"data_source_id"' in responses.calls[1].request.body


def test_mover_pagina_tipo_pai_invalido_levanta():
    client = criar_client()
    with pytest.raises(ValueError):
        client.mover_pagina("pag1", "destino1", tipo_pai="workspace")


@responses.activate
def test_mover_database_manda_o_pai_novo():
    responses.add(
        responses.PATCH, f"{NOTION_BASE_URL}/databases/db1", json={"id": "db1"}, status=200
    )
    client = criar_client()
    client.mover_database("db1", "destino1")
    headers = responses.calls[0].request.headers
    assert headers["Notion-Version"] == "2025-09-03"
    assert b"destino1" in responses.calls[0].request.body


@responses.activate
def test_renomear_database_manda_o_titulo_sem_espacos():
    responses.add(
        responses.PATCH, f"{NOTION_BASE_URL}/databases/db1", json={"id": "db1"}, status=200
    )
    client = criar_client()
    client.renomear_database("db1", "  banco de ideias  ")
    headers = responses.calls[0].request.headers
    assert headers["Notion-Version"] == "2025-09-03"
    assert b"banco de ideias" in responses.calls[0].request.body


def test_renomear_database_titulo_vazio_levanta():
    client = criar_client()
    with pytest.raises(ValueError, match="novo_titulo"):
        client.renomear_database("db1", "   ")


@responses.activate
def test_enviar_arquivo_faz_dois_passos_e_retorna_id():
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/file_uploads",
        json={"id": "upload42"},
        status=200,
    )
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/file_uploads/upload42/send",
        json={"id": "upload42", "status": "uploaded"},
        status=200,
    )
    client = criar_client()
    uid = client.enviar_arquivo(b"conteudo", "relatorio.docx", "application/msword")
    assert uid == "upload42"
    assert len(responses.calls) == 2
    assert responses.calls[1].request.url.endswith("/file_uploads/upload42/send")


@responses.activate
def test_enviar_arquivo_erro_no_send_levanta():
    responses.add(
        responses.POST, f"{NOTION_BASE_URL}/file_uploads", json={"id": "u1"}, status=200
    )
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/file_uploads/u1/send",
        json={"message": "too large"},
        status=400,
    )
    client = criar_client()
    with pytest.raises(NotionHTTPError):
        client.enviar_arquivo(b"x", "a.bin")


def test_enviar_arquivo_acima_do_limite_levanta():
    from felixo_notion_mcp.core.constants import NOTION_UPLOAD_MAX_BYTES

    client = criar_client()
    grande = b"\0" * (NOTION_UPLOAD_MAX_BYTES + 1)
    with pytest.raises(ValueError, match="20 MB"):
        client.enviar_arquivo(grande, "grande.bin")


@responses.activate
def test_enviar_arquivo_acima_do_limite_do_workspace_recusa_antes_de_subir():
    limite = 5 * 1024 * 1024
    responses.add(
        responses.GET,
        f"{NOTION_BASE_URL}/users/me",
        json={"bot": {"workspace_limits": {"max_file_upload_size_in_bytes": limite}}},
    )
    with pytest.raises(ValueError, match=r"\(5 MB\) por arquivo deste workspace"):
        criar_client().enviar_arquivo(b"\0" * (limite + 1), "livro.pdf")
    # Só a leitura do limite: nenhum upload foi criado.
    assert [c.request.method for c in responses.calls] == ["GET"]


@pytest.mark.parametrize(
    "bot",
    [
        {"workspace_limits": {"max_file_upload_size_in_bytes": 5 * 1024**3}},
        {},  # a documentação admite `bot` vazio: aí vale só o teto de 20 MB
    ],
)
@responses.activate
def test_enviar_arquivo_sobe_quando_o_workspace_aceita(bot):
    responses.add(responses.GET, f"{NOTION_BASE_URL}/users/me", json={"bot": bot})
    responses.add(responses.POST, f"{NOTION_BASE_URL}/file_uploads", json={"id": "u1"})
    responses.add(responses.POST, f"{NOTION_BASE_URL}/file_uploads/u1/send", json={"id": "u1"})
    assert criar_client().enviar_arquivo(b"\0" * (5 * 1024 * 1024 + 1), "livro.pdf") == "u1"


@responses.activate
def test_enviar_arquivo_retenta_send_em_429(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda *_: None)
    responses.add(
        responses.POST, f"{NOTION_BASE_URL}/file_uploads", json={"id": "u2"}, status=200
    )
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/file_uploads/u2/send",
        json={"message": "rate limited"},
        status=429,
    )
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/file_uploads/u2/send",
        json={"id": "u2", "status": "uploaded"},
        status=200,
    )
    client = NotionClient(token=TOKEN, max_retries=2, backoff_base=0.0)
    uid = client.enviar_arquivo(b"x", "a.bin")
    assert uid == "u2"
    assert len(responses.calls) == 3


@responses.activate
def test_enviar_arquivo_falha_de_rede_no_send_retenta(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda *_: None)
    responses.add(
        responses.POST, f"{NOTION_BASE_URL}/file_uploads", json={"id": "u3"}, status=200
    )
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/file_uploads/u3/send",
        body=requests.ConnectionError("queda de rede"),
    )
    responses.add(
        responses.POST,
        f"{NOTION_BASE_URL}/file_uploads/u3/send",
        json={"id": "u3", "status": "uploaded"},
        status=200,
    )
    client = NotionClient(token=TOKEN, max_retries=1, backoff_base=0.0)
    uid = client.enviar_arquivo(b"x", "a.bin")
    assert uid == "u3"


# -- criar_database estendido ------------------------------------------------


@responses.activate
def test_criar_database_minimo_nao_envia_campos_opcionais():
    responses.add(
        responses.POST, f"{NOTION_BASE_URL}/databases", json={"id": "db1"}, status=200
    )
    client = criar_client()
    client.criar_database("page1", "Projetos", {"Nome": {"title": {}}})
    corpo = responses.calls[0].request.body
    assert b"is_inline" not in corpo
    assert b"icon" not in corpo
    assert b"description" not in corpo
    assert b"unique_id" not in corpo


@responses.activate
def test_criar_database_com_inline_icone_descricao_e_prefixo():
    responses.add(
        responses.POST, f"{NOTION_BASE_URL}/databases", json={"id": "db1"}, status=200
    )
    client = criar_client()
    client.criar_database(
        "page1",
        "Cadastro",
        {"Nome": {"title": {}}},
        is_inline=True,
        icone="📇",
        descricao="Cadastro de contas",
        prefixo_id="DVIP",
    )
    import json as _json

    corpo = _json.loads(responses.calls[0].request.body)
    assert corpo["is_inline"] is True
    assert corpo["icon"] == {"type": "emoji", "emoji": "📇"}
    assert corpo["description"][0]["text"]["content"] == "Cadastro de contas"
    colunas = corpo["initial_data_source"]["properties"]
    assert colunas["ID"] == {"unique_id": {"prefix": "DVIP"}}


def test_criar_database_prefixo_id_conflita_com_propriedade_id():
    client = criar_client()
    with pytest.raises(ValueError):
        client.criar_database(
            "page1",
            "Cadastro",
            {"Nome": {"title": {}}, "ID": {"rich_text": {}}},
            prefixo_id="DVIP",
        )


def test_criar_database_prefixo_id_nao_muta_propriedades_do_chamador():
    props = {"Nome": {"title": {}}}
    client = criar_client()
    with responses.RequestsMock() as rsps:
        rsps.add(
            responses.POST, f"{NOTION_BASE_URL}/databases", json={"id": "db1"}, status=200
        )
        client.criar_database("page1", "Cadastro", props, prefixo_id="DVIP")
    assert "ID" not in props
